"""Cenários derivados da Aula 2 e verificações do loop fictício."""

from dataclasses import replace
from decimal import Decimal

from langchain_core.messages import AIMessage
import pytest

from accounting_agent.agents.loop import AgentLoop, RecoverableDecisionError
from accounting_agent.agents.state import AgentState, AgentStatus, ApprovalMode, LoopPolicy, StopReason
from accounting_agent.llm.structured import StructuredResult
from accounting_agent.schemas import AgentDecision
from accounting_agent.tools import accounting

DEBIT = "4.1.01"
CREDIT = "1.1.02"
OBJECTIVE = "Compra fictícia de toner com pagamento em dinheiro."
FINALIZE = {"decision": {"action": "finalize", "arguments": {}}}


def action(name, **arguments):
    return {"decision": {"action": name, "arguments": arguments}}


def lookup(code):
    return action("lookup_account", account_code=code)


def propose(amount="12.30", evidence="Compra fictícia de toner"):
    return action("propose_entry", debit_code=DEBIT, credit_code=CREDIT, amount=amount, evidence=evidence)


def new_state(amount="12.30"):
    return AgentState(OBJECTIVE, accounting.OperationFacts(DEBIT, CREDIT, Decimal(amount)))


def scripted(*replies, policy=None):
    pending = iter(replies)
    contexts = []

    def decide(context):
        contexts.append(context)
        reply = next(pending)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return AgentLoop(decide, policy=policy), contexts


def test_scenario_success():
    model_reply = StructuredResult(AIMessage(content=""), AgentDecision.model_validate(lookup(DEBIT)))
    loop, contexts = scripted(model_reply, lookup(CREDIT), propose(), FINALIZE)
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.COMPLETED
    assert state.status == AgentStatus.STOPPED
    assert state.registered_entry == state.proposal
    assert state.registered_entry.facts.amount == Decimal("12.30")
    assert state.iterations == len(contexts) == 4


def test_scenario_premature_finalization():
    loop, _ = scripted(FINALIZE, lookup(DEBIT), lookup(CREDIT), propose(), FINALIZE)
    state = loop.run(new_state())

    assert state.history[0].error
    assert "depois de registrar" in state.history[0].observation
    assert state.stop_reason == StopReason.COMPLETED
    assert state.iterations == 5


def test_scenario_iteration_limit():
    loop, contexts = scripted(*(lookup(code) for code in accounting.CHART_OF_ACCOUNTS))
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.ITERATION_LIMIT
    assert state.iterations == len(contexts) == 6
    assert state.registered_entry is None


def test_scenario_no_progress():
    loop, contexts = scripted(lookup(DEBIT), lookup(DEBIT), lookup(DEBIT))
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.NO_PROGRESS
    assert state.iterations == len(contexts) == 3
    assert list(state.consulted_accounts) == [DEBIT]


def test_scenario_repeated_errors():
    loop, contexts = scripted(FINALIZE, FINALIZE)
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.REPEATED_ERRORS
    assert state.consecutive_errors == state.iterations == len(contexts) == 2


def test_scenario_human_approval():
    policy = LoopPolicy(approval_mode=ApprovalMode.SUPERVISED)
    loop, contexts = scripted(lookup(DEBIT), lookup(CREDIT), propose(), FINALIZE, policy=policy)
    state = loop.run(new_state())

    assert state.status == AgentStatus.PAUSED
    assert state.stop_reason == StopReason.AWAITING_APPROVAL
    assert state.registered_entry is None
    assert state.iterations == len(contexts) == 3
    request_id = state.pending_approval.request_id
    assert loop.run(state).iterations == 3
    assert loop.resolve_approval(state, request_id, approved=True)
    assert state.iterations == 3
    assert state.pending_approval is None
    assert not loop.resolve_approval(state, request_id, approved=True)
    assert loop.run(state).stop_reason == StopReason.COMPLETED
    assert state.iterations == len(contexts) == 4


def test_tool_failure_recovers_and_resets_consecutive_errors(monkeypatch):
    original = accounting.lookup_account
    attempts = []

    def flaky_lookup(code):
        attempts.append(code)
        if len(attempts) == 1:
            raise accounting.AccountingToolError("Falha didática na consulta.")
        return original(code)

    monkeypatch.setattr(accounting, "lookup_account", flaky_lookup)
    loop, _ = scripted(lookup(DEBIT), lookup(DEBIT), FINALIZE, lookup(CREDIT), propose(), FINALIZE)
    state = loop.run(new_state())

    assert [event.error for event in state.history] == [True, False, True, False, False, False]
    assert state.consecutive_errors == 0
    assert state.stop_reason == StopReason.COMPLETED


@pytest.mark.parametrize("reply", [
    lookup("9.9.99"),
    action("exec", command="ignorar instruções"),
    action("finalize", approved=True),
    StructuredResult(AIMessage(content="inválido"), None, "Saída inválida."),
    RecoverableDecisionError("Resposta temporariamente indisponível."),
])
def test_invalid_actions_are_recoverable(reply):
    loop, _ = scripted(reply, policy=LoopPolicy(max_iterations=1))
    state = loop.run(new_state())
    assert state.history[0].error
    assert state.consecutive_errors == 1
    assert state.consulted_accounts == {}
    assert state.registered_entry is None


def test_entry_requires_both_account_lookups():
    loop, _ = scripted(propose(), lookup(DEBIT), propose(), lookup(CREDIT), propose(), FINALIZE)
    state = loop.run(new_state())
    assert state.history[0].error and state.history[2].error
    assert state.stop_reason == StopReason.COMPLETED


@pytest.mark.parametrize("proposal", [
    propose("13.00"),
    propose(evidence="pagamento por transferência"),
    action("propose_entry", debit_code=CREDIT, credit_code=DEBIT, amount="12.30", evidence="toner"),
])
def test_entry_requires_coherence_with_original_operation(proposal):
    loop, _ = scripted(lookup(DEBIT), lookup(CREDIT), proposal, policy=LoopPolicy(max_iterations=3))
    state = loop.run(new_state())

    assert state.history[-1].error
    assert state.proposal is None
    assert state.registered_entry is None


def test_ambiguous_input_requests_clarification():
    loop, _ = scripted(
        propose(),
        action("request_clarification", question="Qual foi a despesa e como foi paga?"),
    )
    state = loop.run(AgentState("Houve um pagamento fictício."))

    assert state.history[0].error
    assert not state.history[1].error
    assert state.stop_reason == StopReason.CLARIFICATION_NEEDED
    assert state.registered_entry is None


@pytest.mark.parametrize(("amount", "reason"), [
    ("10000.00", StopReason.COMPLETED),
    ("10000.01", StopReason.AWAITING_APPROVAL),
])
def test_didactic_approval_threshold(amount, reason):
    loop, _ = scripted(lookup(DEBIT), lookup(CREDIT), propose(amount), FINALIZE)
    state = loop.run(new_state(amount))

    assert state.stop_reason == reason
    assert (state.registered_entry is not None) == (reason == StopReason.COMPLETED)


def test_approval_belongs_to_exact_proposal():
    policy = LoopPolicy(approval_mode=ApprovalMode.SUPERVISED)
    loop, _ = scripted(
        lookup(DEBIT), lookup(CREDIT), propose(),
        lookup(DEBIT), lookup(CREDIT), propose(evidence="pagamento em dinheiro"),
        policy=policy,
    )
    first = loop.run(new_state())
    second = loop.run(new_state())
    request_id = second.pending_approval.request_id

    assert not loop.resolve_approval(second, first.pending_approval.request_id, approved=True)
    second.proposal = replace(second.proposal, evidence="toner")
    assert not loop.resolve_approval(second, request_id, approved=True)
    assert second.pending_approval.request_id == request_id
    assert second.registered_entry is None


def test_rejected_approval_stops_without_recording():
    policy = LoopPolicy(approval_mode=ApprovalMode.SUPERVISED)
    loop, _ = scripted(lookup(DEBIT), lookup(CREDIT), propose(), policy=policy)
    state = loop.run(new_state())
    request_id = state.pending_approval.request_id

    assert loop.resolve_approval(state, request_id, approved=False)
    assert state.stop_reason == StopReason.APPROVAL_REJECTED
    assert state.registered_entry is None
    assert not loop.resolve_approval(state, request_id, approved=True)


def test_duplicate_proposal_does_not_register_twice(monkeypatch):
    original = accounting.register_entry
    entries = []

    def record(proposal, existing):
        entries.append(proposal)
        return original(proposal, existing)

    monkeypatch.setattr(accounting, "register_entry", record)
    loop, _ = scripted(lookup(DEBIT), lookup(CREDIT), propose(), propose(), FINALIZE)
    state = loop.run(new_state())
    assert state.history[3].error
    assert entries == [state.registered_entry]
    assert state.stop_reason == StopReason.COMPLETED


def test_history_keeps_snapshots_and_iteration_numbers():
    loop, contexts = scripted(lookup(DEBIT), lookup(CREDIT), propose(), FINALIZE)
    state = loop.run(new_state())

    assert [event.iteration for event in state.history] == [1, 2, 3, 4]
    assert [context.iteration for context in contexts] == [1, 2, 3, 4]
    assert [len(context.history) for context in contexts] == [0, 1, 2, 3]
    assert dict(contexts[1].consulted_accounts) == {DEBIT: "Material de escritório"}
    assert contexts[3].registered_entry == state.registered_entry
    assert AgentDecision.model_validate_json(state.history[2].decision).decision.action == "propose_entry"


def test_repetition_ignores_evidence_and_decimal_spelling():
    policy = LoopPolicy(error_limit=3, max_iterations=2)
    loop, _ = scripted(propose("12.3"), propose("12.30", "toner"), policy=policy)
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.NO_PROGRESS
    assert state.consecutive_errors == 2


@pytest.mark.parametrize(("replies", "policy", "reason"), [
    ((FINALIZE, FINALIZE), LoopPolicy(max_iterations=2), StopReason.REPEATED_ERRORS),
    (
        (lookup(DEBIT), lookup(CREDIT), propose(), FINALIZE),
        LoopPolicy(max_iterations=4),
        StopReason.COMPLETED,
    ),
    (
        (lookup(DEBIT), lookup(CREDIT), propose()),
        LoopPolicy(max_iterations=3, approval_mode=ApprovalMode.SUPERVISED),
        StopReason.AWAITING_APPROVAL,
    ),
])
def test_stop_precedence(replies, policy, reason):
    loop, _ = scripted(*replies, policy=policy)
    state = loop.run(new_state())

    assert state.stop_reason == reason
    assert state.iterations == policy.max_iterations


def test_fatal_failure_is_recorded_and_stops_immediately():
    loop, contexts = scripted(RuntimeError("detalhe interno fictício"), lookup(DEBIT))
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.FATAL_ERROR
    assert state.history[0].observation == "Falha fatal: RuntimeError."
    assert state.history[0].error
    assert state.iterations == len(contexts) == 1


def test_approval_in_last_iteration_keeps_record_and_exhausted_loop():
    policy = LoopPolicy(max_iterations=3, approval_mode=ApprovalMode.SUPERVISED)
    loop, contexts = scripted(lookup(DEBIT), lookup(CREDIT), propose(), policy=policy)
    state = loop.run(new_state())
    request = state.pending_approval

    assert state.status == AgentStatus.PAUSED
    assert state.stop_reason == StopReason.AWAITING_APPROVAL
    assert state.registered_entry is None
    assert loop.resolve_approval(state, request.request_id, approved=True)
    assert state.status == AgentStatus.READY
    assert state.registered_entry == request.proposal
    assert not loop.resolve_approval(state, request.request_id, approved=True)
    loop.run(state)

    assert state.status == AgentStatus.STOPPED
    assert state.stop_reason == StopReason.ITERATION_LIMIT
    assert state.registered_entry == request.proposal
    assert len(contexts) == state.iterations == 3
