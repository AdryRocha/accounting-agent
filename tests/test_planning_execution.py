"""Exercita Planner, Function Calling e aprovação do Ciclo 1 sem provedor."""

from dataclasses import replace
from decimal import Decimal
import json
import socket
from types import SimpleNamespace

from langchain_core.messages import AIMessage
import pytest

from accounting_agent.agents import planning_loop
from accounting_agent.agents.planning_loop import CYCLE_TOOLS, PlanningLoop, PlanningState, build_planning_loop
from accounting_agent.agents.state import ApprovalMode, LoopPolicy, StopReason
from accounting_agent.chart_of_accounts import CYCLE_ONE_CHART
from accounting_agent.config import Settings
from accounting_agent.llm import planner, tool_calling
from accounting_agent.llm.budget import BudgetPolicy, PreparedCall
from accounting_agent.llm.planner import PlannerReply
from accounting_agent.llm.tool_calling import ToolModelReply
from accounting_agent.planning import PlannerDecision
from accounting_agent.tools import accounting

OPERATION_A = (
    "Pagamento do aluguel do escritório referente a novembro de 2026, R$ 2.500,00, "
    "por transferência bancária."
)
PREMISE_A = "A despesa de aluguel ainda não foi reconhecida."
OPERATION_B = "Compra de material de escritório à vista, R$ 480,00, paga em dinheiro."
OPERATION_C = "Recebimento de R$ 1.200,00 de um cliente, referente a duplicata, depositado na conta bancária."
USAGE = {"input_tokens": 120, "output_tokens": 20, "total_tokens": 140}
SETTINGS = Settings("ficticia", "gpt-6-luna", 300, 30)


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def unavailable(*args, **kwargs):
        pytest.fail("As trajetórias do Ciclo 1 devem permanecer offline.")

    monkeypatch.setattr(socket.socket, "connect", unavailable)
    monkeypatch.setattr(socket, "create_connection", unavailable)


def plan_payload(amount="2500.00", evidence="R$ 2.500,00"):
    return {"result": {
        "objective": "Registrar a operação fictícia descrita.",
        "amount": amount, "amount_evidence": evidence,
        "steps": [
            {"tool": "consultar_plano_de_contas", "purpose": "Identificar contas aplicáveis."},
            {"tool": "registrar_lancamento", "purpose": "Submeter a proposta à aprovação."},
            {"tool": "finalizar", "purpose": "Confirmar o efeito fictício."},
        ],
    }}


def entry_args(operation=OPERATION_A, debit="4.1.2", credit="1.1.2", amount="2500.00"):
    return {
        "debit_code": debit, "credit_code": credit, "debit_amount": amount, "credit_amount": amount,
        "evidence": operation, "justification": "Reconhece o evento conforme o documento e a forma de pagamento.",
    }


def native(name, arguments, number):
    return AIMessage(
        content="", usage_metadata=USAGE,
        tool_calls=[{"name": name, "args": arguments, "id": f"call_{number}"}],
    )


def injected(plan, turns, *, budget=None, policy=None, usage=USAGE):
    provided = iter(turns)
    requests = []

    def prepare_plan(operation, premise):
        def invoke():
            requests.append("planner")
            return PlannerReply(AIMessage(content=json.dumps(plan), usage_metadata=usage))
        return PreparedCall(SETTINGS.model, 100, 60, invoke)

    def prepare_execution(context):
        def invoke():
            requests.append(context.next_tool)
            return ToolModelReply(next(provided), registry=CYCLE_TOOLS)
        return PreparedCall(SETTINGS.model, 100, 60, invoke)

    return PlanningLoop(prepare_plan, prepare_execution, budget=budget, policy=policy), requests


@pytest.mark.parametrize(("operation", "premise", "debit", "credit", "amount", "evidence"), [
    (OPERATION_A, PREMISE_A, "4.1.2", "1.1.2", "2500.00", "R$ 2.500,00"),
    (OPERATION_B, None, "4.1.1", "1.1.1", "480.00", "R$ 480,00"),
    (OPERATION_C, None, "1.1.2", "1.1.3", "1200.00", "R$ 1.200,00"),
], ids=["A", "B", "C"])
def test_cycle_operation_uses_langchain_adapters_and_human_approval(
    monkeypatch, operation, premise, debit, credit, amount, evidence,
):
    messages_by_call = []
    tools_by_call = []
    pending = iter([
        AIMessage(content=json.dumps(plan_payload(amount, evidence)), usage_metadata=USAGE),
        native("consultar_plano_de_contas", {}, 2),
        native("registrar_lancamento", entry_args(operation, debit, credit, amount), 3),
        native("finalizar", {}, 4),
    ])

    class Model:
        def bind(self, **kwargs):
            assert kwargs == {"response_format": {"type": "json_object"}}
            return self

        def bind_tools(self, definitions, **kwargs):
            assert kwargs == {"strict": True, "parallel_tool_calls": False, "tool_choice": "required"}
            tools_by_call.append(tuple(item["name"] for item in definitions))
            return self

        def invoke(self, messages):
            messages_by_call.append(messages)
            return next(pending)

    def build(*args):
        return SimpleNamespace(last=Model())

    monkeypatch.setattr(planner, "build_chain", build)
    monkeypatch.setattr(tool_calling, "build_chain", build)
    loop = build_planning_loop(SETTINGS)
    state = loop.run(PlanningState(operation, premise=premise))
    assert state.stop_reason == StopReason.AWAITING_APPROVAL
    assert state.pending_approval is not None and state.registered_entry is None
    assert state.completed_steps == 1
    assert state.history[0].observation == "Plano registrado antes das ferramentas."
    assert state.history[0].iteration == 1 and state.history[1].iteration == 2
    assert json.loads(messages_by_call[0][1].content) == {"operacao": operation, "premissa_confirmada": premise}
    for messages in messages_by_call[:2]:
        assert all(code not in message.content for code in CYCLE_ONE_CHART for message in messages)
    assert dict(CYCLE_ONE_CHART) == json.loads(state.tool_messages[1].content)
    approval = state.pending_approval.request_id
    assert not loop.resolve_approval(state, "outra_solicitacao", approved=True)
    assert loop.resolve_approval(state, approval, approved=True)
    assert not loop.resolve_approval(state, approval, approved=True)
    assert state.completed_steps == 2
    loop.run(state)
    report = state.report()
    assert state.stop_reason == StopReason.COMPLETED and state.completed_steps == 3
    assert report["orcamento"]["chamadas"] == state.iterations == 4
    assert report["orcamento"]["tokens_entrada"] == 480
    assert tools_by_call == [("consultar_plano_de_contas",), ("registrar_lancamento",), ("finalizar",)]
    assert report["lancamento"]["debito"] == {"conta": debit, "valor": amount}
    assert report["lancamento"]["credito"] == {"conta": credit, "valor": amount}
    assert report["lancamento"]["justificativa"] == entry_args()["justification"]
    assert report["lancamento"]["evidencia"] == operation
    assert isinstance(state.registered_entry.facts.amount, Decimal)


def test_operation_a_without_premise_requests_clarification():
    question = "O aluguel de novembro já foi reconhecido antes do pagamento?"
    loop, calls = injected({"result": {"question": question}}, [])
    execution = loop.run(PlanningState(OPERATION_A))
    assert execution.stop_reason == StopReason.CLARIFICATION_NEEDED
    assert execution.history[-1].observation == question
    assert execution.plan is None and execution.registered_entry is None
    assert calls == ["planner"] and not execution.tool_messages


@pytest.mark.parametrize("problem", ["wrong_order", "wrong_amount", "wrong_evidence", "duplicated_amount"])
def test_invalid_plan_never_reaches_tools(problem):
    plan, operation = plan_payload(), OPERATION_A
    if problem == "wrong_order":
        plan["result"]["steps"].reverse()
    elif problem == "wrong_amount":
        plan["result"]["amount"] = "1.00"
    elif problem == "wrong_evidence":
        plan["result"]["amount_evidence"] = "2.500,00"
    else:
        operation += " Também há R$ 10,00."
    loop, calls = injected(plan, [])
    execution = loop.run(PlanningState(operation, premise=PREMISE_A))
    assert execution.stop_reason == StopReason.INVALID_PLAN
    assert execution.completed_steps == 0 and execution.registered_entry is None
    assert calls == ["planner"]


def test_plan_without_matching_history_cannot_open_executor():
    state = PlanningState(OPERATION_A, premise=PREMISE_A)
    state.plan = PlannerDecision.model_validate_json(json.dumps(plan_payload())).result
    loop, calls = injected(plan_payload(), [])
    loop.run(state)
    assert state.stop_reason == StopReason.INVALID_PLAN and not calls


def test_out_of_order_and_unbalanced_actions_do_not_advance():
    incorrect = {**entry_args(), "credit_amount": "2500.01"}
    turns = [
        native("registrar_lancamento", entry_args(), 2),
        native("consultar_plano_de_contas", {}, 3),
        native("registrar_lancamento", incorrect, 4),
        native("registrar_lancamento", entry_args(), 5),
        native("finalizar", {}, 6),
    ]
    loop, calls = injected(plan_payload(), turns)
    state = loop.run(PlanningState(OPERATION_A, premise=PREMISE_A))
    assert calls == ["planner", "consultar_plano_de_contas", "consultar_plano_de_contas",
                     "registrar_lancamento", "registrar_lancamento"]
    assert [message.content for message in state.tool_messages if getattr(message, "status", None) == "error"] == [
        "fora_do_plano", "acao_rejeitada",
    ]
    assert state.completed_steps == 1 and state.registered_entry is None
    assert loop.resolve_approval(state, state.pending_approval.request_id, approved=True)
    loop.run(state)
    assert state.stop_reason == StopReason.COMPLETED


@pytest.mark.parametrize("change", [
    {"debit_code": "9.9.9"}, {"debit_code": "1.1.2"},
    {"debit_amount": "99.00", "credit_amount": "99.00"},
    {"evidence": "Evento sem amparo no texto."},
])
def test_invalid_postings_never_create_proposals(change):
    proposal = native("registrar_lancamento", {**entry_args(), **change}, 3)
    policy = LoopPolicy(approval_mode=ApprovalMode.SUPERVISED, error_limit=1)
    loop, _ = injected(plan_payload(), [native("consultar_plano_de_contas", {}, 2), proposal], policy=policy)
    state = loop.run(PlanningState(OPERATION_A, premise=PREMISE_A))
    assert state.stop_reason == StopReason.REPEATED_ERRORS
    assert state.proposal is state.pending_approval is state.registered_entry is None
    assert state.completed_steps == 1


def test_rejected_proposal_keeps_registration_pending():
    loop, calls = injected(plan_payload(), [
        native("consultar_plano_de_contas", {}, 2), native("registrar_lancamento", entry_args(), 3),
    ])
    state = loop.run(PlanningState(OPERATION_A, premise=PREMISE_A))
    assert loop.resolve_approval(state, state.pending_approval.request_id, approved=False)
    assert state.stop_reason == StopReason.APPROVAL_REJECTED
    assert state.completed_steps == 1 and state.registered_entry is None and len(calls) == 3


def test_budget_counts_planner_before_authorizing_executor():
    # A primeira chamada cabe, mas a segunda não cabe depois dos tokens observados.
    policy = replace(BudgetPolicy(), limit_usd=Decimal("0.00005"))
    loop, calls = injected(plan_payload(), [], budget=policy)
    state = loop.run(PlanningState(OPERATION_A, premise=PREMISE_A))
    assert state.stop_reason == StopReason.BUDGET_LIMIT and state.plan is not None
    assert calls == ["planner"] and state.budget_usage.calls == 1
    assert state.completed_steps == 0 and not state.tool_messages


def test_unknown_planner_usage_stops_without_recording_plan():
    loop, calls = injected(plan_payload(), [], usage=None)
    state = loop.run(PlanningState(OPERATION_A, premise=PREMISE_A))
    assert state.stop_reason == StopReason.UNKNOWN_USAGE
    assert state.budget_usage.unknown_calls == 1 and calls == ["planner"]
    assert state.plan is None and not state.tool_messages


def test_failed_catalog_read_does_not_advance(monkeypatch):
    attempts = []

    def unavailable():
        attempts.append(1)
        raise accounting.TemporaryReadError("Detalhe interno.")

    monkeypatch.setattr(planning_loop, "read_cycle_chart", unavailable)
    monkeypatch.setattr(accounting, "sleep", lambda _: None)
    policy = LoopPolicy(approval_mode=ApprovalMode.SUPERVISED, error_limit=1)
    loop, _ = injected(plan_payload(), [native("consultar_plano_de_contas", {}, 2)], policy=policy)
    state = loop.run(PlanningState(OPERATION_A, premise=PREMISE_A))
    assert len(attempts) == 3 and state.completed_steps == 0
    assert state.stop_reason == StopReason.REPEATED_ERRORS and not state.consulted_accounts
    assert state.tool_messages[-1].content == "falha_temporaria_de_consulta"


def test_adapters_prepare_with_real_langchain_without_invoking_provider():
    plan = PlannerDecision.model_validate_json(json.dumps(plan_payload())).result
    state = PlanningState(OPERATION_A, premise=PREMISE_A)
    state.plan = plan
    planning_call = planner.prepare_planner(state.objective, state.premise, SETTINGS)
    execution_call = planning_loop.prepare_cycle_executor(state.context(), SETTINGS)
    assert planning_call.model == execution_call.model == SETTINGS.model
    assert planning_call.estimated_input_tokens > 0 and execution_call.estimated_input_tokens > 0
