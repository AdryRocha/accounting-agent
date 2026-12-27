"""Exercita o caminho nativo e as invariantes compartilhadas, sem rede."""

from dataclasses import replace
from decimal import Decimal
import json
import socket

from langchain_core.messages import AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
import pytest

from accounting_agent import config
from accounting_agent.agents.loop import AgentLoop
from accounting_agent.agents.state import AgentState, ApprovalMode, LoopPolicy, StopReason
from accounting_agent.llm import tool_calling, tool_calling_validation
from accounting_agent.llm.budget import BudgetPolicy, PreparedCall
from accounting_agent.llm.tool_calling import ToolModelReply
from accounting_agent.tools import accounting


USAGE = {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120}
FACTS = accounting.OperationFacts("4.1.05", "1.1.01", Decimal("12.30"))
LOOKUPS = [
    ("consultar_plano_de_contas", {"account_code": code}) for code in (FACTS.debit_code, FACTS.credit_code)
]
PROPOSE = ("registrar_lancamento", {
    "debit_code": FACTS.debit_code, "credit_code": FACTS.credit_code, "amount": "12.30",
    "evidence": "Despesa fictícia",
})
FINALIZE = ("finalizar", {})
UNKNOWN_TOOL = ("ferramenta_desconhecida", {})
UNKNOWN_ACCOUNT = ("consultar_plano_de_contas", {"account_code": "9.9.99"})
REVERSE = ("estornar_lancamento", {"numero_lancamento": 1, "motivo": "Correção fictícia"})


@pytest.fixture(autouse=True)
def block_external_access(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Acesso a rede ou configuração local em teste offline.")

    monkeypatch.setattr(config, "load_dotenv", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(ChatOpenAI, "_generate", forbidden)


def scripted(*steps, policy=None, budget=None, usage=USAGE, estimate=100):
    sent = []

    def prepare(context):
        step = steps[context.iteration - 1]

        def invoke():
            sent.append(context)
            calls = []
            if step is not None:
                name, args = step
                calls.append({"name": name, "args": args, "id": f"call_{context.iteration}"})
            return ToolModelReply(AIMessage(content="", usage_metadata=usage, tool_calls=calls))

        return PreparedCall("gpt-6-luna", estimate, 80, invoke)

    return AgentLoop(prepare_decision=prepare, policy=policy, budget=budget), sent


def state(**kwargs):
    return AgentState("Despesa fictícia.", FACTS, **kwargs)


def outcomes(execution):
    return [message for message in execution.tool_messages if isinstance(message, ToolMessage)]


def test_offline_entry_point_and_transcript(capsys):
    assert tool_calling_validation.main([]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["modo"] == "offline" and report["chamadas"] == 6 and report["aprovado"]
    execution = tool_calling_validation.run_offline()
    assert [message.tool_call_id for message in outcomes(execution)] == [f"sim_{i}" for i in range(1, 7)]
    original, reversal = execution.registered_entry, execution.registered_reversal
    assert reversal.original_entry_id == execution.registered_entry_id
    assert reversal.facts.debit_code == original.facts.credit_code
    assert reversal.facts.credit_code == original.facts.debit_code
    assert reversal.facts.amount == original.facts.amount
    assert "Saldo fictício" in outcomes(execution)[2].content
    assert "Número do lançamento: 1." in outcomes(execution)[3].content


def test_negative_money_is_correlated_without_dispatching_write(monkeypatch):
    def forbidden(*args):
        pytest.fail("Uma proposta negativa chegou à ferramenta de escrita.")

    monkeypatch.setattr(accounting, "prepare_entry", forbidden)
    negative = (PROPOSE[0], {**PROPOSE[1], "amount": "-1.00"})
    loop, _ = scripted(*LOOKUPS, negative, policy=LoopPolicy(max_iterations=3))
    execution = loop.run(state())
    result = outcomes(execution)[-1]
    assert (result.tool_call_id, result.status, result.content) == ("call_3", "error", "argumentos_invalidos")
    assert execution.registered_entry is None and execution.pending_approval is None


def test_unknown_tool_is_correlated_and_has_no_effect():
    loop, _ = scripted(UNKNOWN_TOOL, policy=LoopPolicy(max_iterations=1))
    execution = loop.run(state())
    result = outcomes(execution)[0]
    assert (result.tool_call_id, result.status, result.content) == ("call_1", "error", "ferramenta_inexistente")
    assert not execution.consulted_accounts and execution.registered_entry is None


def test_unknown_account_is_rejected_before_dispatch(monkeypatch):
    def forbidden(*args):
        pytest.fail("Uma conta inexistente chegou ao mecanismo de retentativa.")

    monkeypatch.setattr(accounting, "retry_safe_read", forbidden)
    loop, _ = scripted(UNKNOWN_ACCOUNT, policy=LoopPolicy(max_iterations=1))
    execution = loop.run(state())
    result = outcomes(execution)[0]
    assert (result.tool_call_id, result.status, result.content) == ("call_1", "error", "argumentos_invalidos")
    assert not execution.consulted_accounts


def test_native_agent_recovers_after_error_and_finalizes():
    policy = LoopPolicy(approval_mode=ApprovalMode.DIDACTIC)
    loop, sent = scripted(UNKNOWN_TOOL, *LOOKUPS, PROPOSE, FINALIZE, policy=policy)
    execution = loop.run(state())
    assert [message.status for message in outcomes(execution)] == ["error", "success", "success", "success", "success"]
    assert execution.consecutive_errors == 0
    assert execution.stop_reason == StopReason.COMPLETED and execution.iterations == len(sent) == 5


def test_native_agent_stops_after_two_consecutive_errors():
    loop, sent = scripted(UNKNOWN_TOOL, UNKNOWN_ACCOUNT, LOOKUPS[0])
    execution = loop.run(state())
    assert execution.stop_reason == StopReason.REPEATED_ERRORS
    assert execution.consecutive_errors == execution.iterations == len(sent) == 2
    assert [message.status for message in outcomes(execution)] == ["error", "error"]


def test_native_agent_stops_at_iteration_limit_despite_progress():
    loop, sent = scripted(*LOOKUPS, PROPOSE, policy=LoopPolicy(max_iterations=2))
    execution = loop.run(state())
    assert execution.stop_reason == StopReason.ITERATION_LIMIT
    assert execution.iterations == len(sent) == 2 and execution.consecutive_errors == 0
    assert list(execution.consulted_accounts) == [FACTS.debit_code, FACTS.credit_code]
    assert execution.registered_entry is None


def test_native_agent_requires_explicit_finalization_after_registration():
    loop, _ = scripted(*LOOKUPS, PROPOSE, None, FINALIZE)
    execution = loop.run(state())
    assert execution.history[3].observation == "chamada_ausente" and execution.history[3].error
    assert execution.stop_reason == StopReason.COMPLETED and execution.iterations == 5


def test_balance_requires_application_data_and_accepts_decimal_zero_and_negative():
    step = ("consultar_saldo", {"account_code": "1.1.01"})
    for value in (None, Decimal("0.00"), Decimal("-12.30")):
        execution = state(fictitious_balances={} if value is None else {"1.1.01": value})
        loop, _ = scripted(step, policy=LoopPolicy(max_iterations=1))
        loop.run(execution)
        result = outcomes(execution)[0]
        if value is None:
            assert result.status == "error" and result.content == "saldo_nao_informado"
        else:
            assert result.status == "success" and str(value) in result.content


def assert_transient_read_recovers(monkeypatch, failures, expected_waits):
    previous = accounting.lookup_account
    attempts = []
    waits = []

    def temporary(code):
        attempts.append(code)
        if len(attempts) <= failures:
            raise accounting.TemporaryReadError("detalhe privado")
        return previous(code)

    monkeypatch.setattr(accounting, "lookup_account", temporary)
    monkeypatch.setattr(accounting, "sleep", waits.append)
    loop, sent = scripted(LOOKUPS[0], policy=LoopPolicy(max_iterations=1))
    execution = loop.run(state())
    assert attempts == [FACTS.debit_code] * (failures + 1)
    assert waits == expected_waits
    assert len(sent) == execution.budget_usage.calls == 1
    assert outcomes(execution)[0].status == "success"


def test_transient_read_is_retried_once_without_another_model_call(monkeypatch):
    assert_transient_read_recovers(monkeypatch, failures=1, expected_waits=[0.05])


def test_transient_read_recovers_on_third_attempt_without_another_model_call(monkeypatch):
    assert_transient_read_recovers(monkeypatch, failures=2, expected_waits=[0.05, 0.10])


def test_transient_read_exhaustion_is_correlated_and_sanitized(monkeypatch):
    attempts = []
    waits = []

    def unavailable(code):
        attempts.append(code)
        raise accounting.TemporaryReadError("marcador privado")

    monkeypatch.setattr(accounting, "lookup_account", unavailable)
    monkeypatch.setattr(accounting, "sleep", waits.append)
    loop, sent = scripted(LOOKUPS[0], policy=LoopPolicy(max_iterations=1))
    execution = loop.run(state())
    assert len(attempts) == 3 and waits == [0.05, 0.10] and len(sent) == 1
    result = outcomes(execution)[0]
    assert result.status == "error" and result.content == "falha_temporaria_de_consulta"


def test_pending_approval_is_bound_to_the_call_and_consumed_once():
    loop, sent = scripted(*LOOKUPS, PROPOSE, PROPOSE, FINALIZE,
                          policy=LoopPolicy(approval_mode=ApprovalMode.SUPERVISED))
    execution = loop.run(state())
    approval_id = execution.pending_approval.request_id
    assert execution.registered_entry is None and execution.pending_tool_call_id == "call_3"
    assert len(outcomes(execution)) == 2
    assert not loop.resolve_approval(execution, "invalida", approved=True)
    assert loop.resolve_approval(execution, approval_id, approved=True)
    assert not loop.resolve_approval(execution, approval_id, approved=True)
    original = execution.registered_entry
    loop.run(execution)
    assert execution.registered_entry is original and execution.registered_entry_id == execution.operation_id
    assert sent[3].tool_messages[-1].tool_call_id == "call_3"
    assert outcomes(execution)[3].status == "error"
    assert execution.stop_reason == StopReason.COMPLETED


@pytest.mark.parametrize("approved", [True, False])
def test_reversal_requires_approval_even_in_didactic_mode_and_preserves_original(approved):
    execution = state(expects_reversal=True)
    reverse = REVERSE
    loop, _ = scripted(*LOOKUPS, PROPOSE, reverse, reverse, FINALIZE)
    loop.run(execution)
    original = execution.registered_entry
    assert original is not None and execution.registered_reversal is None
    assert execution.stop_reason == StopReason.AWAITING_APPROVAL
    approval_id = execution.pending_approval.request_id
    assert loop.resolve_approval(execution, approval_id, approved=approved)
    assert not loop.resolve_approval(execution, approval_id, approved=True)
    assert outcomes(execution)[-1].tool_call_id == "call_4"
    assert execution.registered_entry is original
    if approved:
        loop.run(execution)
        assert outcomes(execution)[4].status == "error"
        assert execution.registered_reversal.original_entry_id == execution.operation_id
        assert execution.stop_reason == StopReason.COMPLETED
    else:
        assert outcomes(execution)[-1].status == "error"
        assert execution.registered_reversal is None and execution.stop_reason == StopReason.APPROVAL_REJECTED


def test_reversal_without_original_and_finalization_without_required_reversal_are_rejected():
    reverse = REVERSE
    loop, _ = scripted(reverse, *LOOKUPS, PROPOSE, FINALIZE, policy=LoopPolicy(max_iterations=5))
    execution = loop.run(state(expects_reversal=True))
    assert outcomes(execution)[0].status == outcomes(execution)[4].status == "error"
    assert execution.registered_entry and execution.registered_reversal is None
    assert execution.stop_reason == StopReason.ITERATION_LIMIT


def test_reversal_rejects_unassigned_positive_number_before_approval():
    reverse = (REVERSE[0], {**REVERSE[1], "numero_lancamento": 2})
    loop, _ = scripted(*LOOKUPS, PROPOSE, reverse, FINALIZE)
    execution = loop.run(state())
    result = outcomes(execution)[3]
    assert (result.tool_call_id, result.status, result.content) == ("call_4", "error", "acao_rejeitada")
    assert execution.registered_entry is not None and execution.registered_reversal is None
    assert execution.pending_approval is None and execution.stop_reason == StopReason.COMPLETED


def test_budget_is_applied_before_dispatch_even_if_the_tool_is_valid():
    policy = replace(BudgetPolicy(), limit_usd=Decimal("0.000001"))
    loop, sent = scripted(LOOKUPS[0], budget=policy)
    execution = loop.run(state())
    assert not sent and not execution.tool_messages
    assert execution.stop_reason == StopReason.BUDGET_LIMIT
    loop, sent = scripted(LOOKUPS[0], usage=None)
    execution = loop.run(state())
    assert len(sent) == 1 and not execution.tool_messages and not execution.consulted_accounts
    assert execution.stop_reason == StopReason.UNKNOWN_USAGE


def test_native_adapter_binds_strict_tools_and_estimates_transcript(monkeypatch):
    settings = config.Settings("fake-test-key", "gpt-6-luna", 300, 30)
    bindings, invocations = [], []

    class Stub:
        last = property(lambda self: self)

        def bind_tools(self, definitions, **kwargs):
            bindings.append((definitions, kwargs))
            return self

        def invoke(self, messages):
            invocations.append(messages)
            return AIMessage(content="", usage_metadata=USAGE)

    monkeypatch.setattr(tool_calling, "build_chain", lambda *_: Stub())
    execution = state()
    first = tool_calling.prepare_tool_decision(execution.context(), settings)
    loop, _ = scripted(LOOKUPS[0], policy=LoopPolicy(max_iterations=1))
    loop.run(execution)
    second = tool_calling.prepare_tool_decision(execution.context(), settings)
    assert not invocations
    assert second.estimated_input_tokens > first.estimated_input_tokens
    assert all(options == {"strict": True, "parallel_tool_calls": False, "tool_choice": "required"}
               for _, options in bindings)
    assert second.invoke().raw.usage_metadata == USAGE
    assert invocations[-1][-1].tool_call_id == "call_1"


def test_bad_batch_is_counted_and_has_no_effect_before_a_valid_turn():
    messages = [
        AIMessage(content="", usage_metadata=USAGE, tool_calls=[
            {"id": "bad_1", "name": "consultar_plano_de_contas", "args": {"account_code": FACTS.debit_code}},
            {"id": "bad_2", "name": "consultar_plano_de_contas", "args": {"account_code": FACTS.credit_code}},
        ]),
        AIMessage(content="", usage_metadata=USAGE, tool_calls=[
            {"id": "ok_1", "name": "consultar_plano_de_contas", "args": {"account_code": FACTS.debit_code}},
        ]),
    ]

    def prepare(context):
        reply = ToolModelReply(messages[context.iteration - 1])
        return PreparedCall("gpt-6-luna", 100, 80, lambda: reply)

    loop = AgentLoop(prepare_decision=prepare, policy=LoopPolicy(max_iterations=2))
    execution = loop.run(state())
    assert execution.budget_usage.calls == 2
    assert set(execution.consulted_accounts) == {FACTS.debit_code}
    assert [(msg.tool_call_id, msg.status) for msg in outcomes(execution)] == [
        ("bad_1", "error"), ("bad_2", "error"), ("ok_1", "success"),
    ]


def test_model_usage_can_exhaust_budget_before_a_valid_action():
    policy = replace(BudgetPolicy(), limit_usd=Decimal("0.000060"))
    high_usage = {"input_tokens": 600, "output_tokens": 20, "total_tokens": 620}
    loop, sent = scripted(LOOKUPS[0], budget=policy, usage=high_usage)
    execution = loop.run(state())
    assert len(sent) == execution.budget_usage.calls == 1
    assert execution.stop_reason == StopReason.BUDGET_LIMIT
    assert not execution.tool_messages and not execution.consulted_accounts


def test_write_exception_is_never_retried_and_error_details_are_hidden(monkeypatch):
    writes = []

    def reject(proposal, existing):
        writes.append(proposal)
        raise accounting.TemporaryReadError("marcador privado em exceção de escrita")

    monkeypatch.setattr(accounting, "register_entry", reject)
    loop, _ = scripted(*LOOKUPS, PROPOSE, policy=LoopPolicy(max_iterations=3))
    execution = loop.run(state())
    assert len(writes) == 1 and execution.registered_entry is None
    assert outcomes(execution)[-1].status == "error"
    assert "privado" not in str(execution.history[-1])


@pytest.mark.parametrize(("answer", "exit_code", "expected_calls"), [("APROVAR", 0, 4), ("rejeitar", 1, 3)])
def test_real_cli_with_simulated_model_requires_explicit_human_approval(monkeypatch, capsys, answer, exit_code,
                                                                        expected_calls):
    validation = tool_calling_validation
    settings = config.Settings("fake-test-key", "gpt-6-luna", 300, 30)
    steps = iter((
        *LOOKUPS,
        ("registrar_lancamento", {
            "debit_code": "4.1.05", "credit_code": "1.1.01", "amount": "890.00",
            "evidence": "conta de luz fictícia",
        }),
        FINALIZE,
    ))
    sent = []

    class Stub:
        last = property(lambda self: self)

        def bind_tools(self, definitions, **kwargs):
            assert {definition["name"] for definition in definitions} == set(validation.REAL_TOOLS)
            assert kwargs["strict"] is True and kwargs["parallel_tool_calls"] is False
            return self

        def invoke(self, messages):
            name, args = next(steps)
            sent.append(name)
            return AIMessage(content="", usage_metadata=USAGE, tool_calls=[
                {"name": name, "args": args, "id": f"call_simulado_{len(sent)}"},
            ])

    original_register = accounting.register_entry
    writes = []
    prompts = []

    def load(*, read_dotenv):
        assert read_dotenv is True
        return settings

    def approve():
        assert not writes
        prompts.append(True)
        return answer

    def record(proposal, existing):
        assert prompts == [True]
        writes.append(proposal)
        return original_register(proposal, existing)

    monkeypatch.setattr(validation.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(validation, "load_settings", load)
    monkeypatch.setattr(tool_calling, "build_chain", lambda *_: Stub())
    monkeypatch.setattr("builtins.input", approve)
    monkeypatch.setattr(accounting, "register_entry", record)
    assert validation.main(["--execute-real"]) == exit_code
    output = capsys.readouterr()
    *attempts, result = map(json.loads, output.out.splitlines())
    assert len(attempts) == result["chamadas"] == expected_calls
    assert len(writes) == (1 if exit_code == 0 else 0)
    assert result["aprovação_humana"] == ("concedida" if writes else "rejeitada")
    assert result["ações"][-1]["status"] == ("success" if writes else "error")
    assert "890.00" in output.err and "fake-test-key" not in output.out + output.err
    assert "call_simulado" not in output.out


def test_real_mode_requires_interactive_input_and_the_full_flag(monkeypatch, capsys):
    validation = tool_calling_validation

    def forbidden(**kwargs):
        pytest.fail("Tentativa de leitura de configuração sem terminal interativo.")

    monkeypatch.setattr(validation.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(validation, "load_settings", forbidden)
    assert validation.main(["--execute-real"]) == 2
    assert "terminal interativo" in capsys.readouterr().err
    with pytest.raises(SystemExit) as error:
        validation.main(["--execute"])
    assert error.value.code == 2


def test_real_scope_rejects_reversal_and_balance_before_dispatch():
    validation = tool_calling_validation

    def prepare(context):
        name, args = REVERSE if context.iteration == 1 else ("consultar_saldo", {"account_code": "1.1.01"})
        raw = AIMessage(content="", usage_metadata=USAGE, tool_calls=[
            {"name": name, "id": f"call_{context.iteration}", "args": args},
        ])
        return PreparedCall("gpt-6-luna", 100, 300, lambda: ToolModelReply(raw))

    def forbidden(_):
        pytest.fail("Ferramenta fora do cenário chegou à aprovação.")

    execution, attempts, approval = validation.run_supervised(prepare, forbidden)
    assert approval is None
    assert len(attempts) == 2 and execution.stop_reason == StopReason.REPEATED_ERRORS
    assert execution.registered_entry is execution.registered_reversal is None
    assert all(result.content == "ferramenta_fora_do_escopo" for result in outcomes(execution))


def test_estimate_real_uses_all_four_calls_under_the_budget(capsys):
    assert tool_calling_validation.main(["--estimate-real"]) == 0
    *attempts, result = map(json.loads, capsys.readouterr().out.splitlines())
    assert len(attempts) == result["chamadas"] == 4
    assert Decimal(result["soma_projetada_usd"]) < Decimal("0.01")
    assert all(item["saída_observada"] == 300 for item in attempts)
    assert result["modo"] == "estimativa_offline"


@pytest.mark.parametrize(("parameter", "value"), [
    ("OPENAI_API_KEY", None),
    ("OPENAI_MODEL", "modelo-ficticio-incompativel"),
    ("OPENAI_MAX_TOKENS", "301"),
    ("OPENAI_MAX_TOKENS", "limite-ficticio-invalido"),
    ("OPENAI_TIMEOUT_SECONDS", "31"),
    ("OPENAI_TIMEOUT_SECONDS", "timeout-ficticio-invalido"),
])
def test_real_mode_diagnoses_configuration_without_leaking_values(monkeypatch, capsys, parameter, value):
    validation = tool_calling_validation
    simulated = {
        "OPENAI_API_KEY": "chave-ficticia-oculta",
        "OPENAI_MODEL": "gpt-6-luna",
        "OPENAI_MAX_TOKENS": "300",
        "OPENAI_TIMEOUT_SECONDS": "30",
    }
    if value is None:
        simulated.pop(parameter)
    else:
        simulated[parameter] = value
    dotenv_calls = []

    def fake_dotenv(path, *, override):
        dotenv_calls.append((path.name, override))

    def forbidden(*args, **kwargs):
        pytest.fail("Configuração inválida chegou ao fluxo do modelo.")

    monkeypatch.setattr(config, "load_dotenv", fake_dotenv)
    monkeypatch.setattr(config.os, "getenv", lambda key, default=None: simulated.get(key, default))
    monkeypatch.setattr(validation.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(validation, "run_supervised", forbidden)
    assert validation.main(["--execute-real"]) == 2
    assert dotenv_calls == [(".env", False)]
    captured = capsys.readouterr()
    assert not captured.out and parameter in captured.err
    assert "chave-ficticia-oculta" not in captured.err
    if value is not None:
        assert value not in captured.err


@pytest.mark.parametrize("args", [[], ["--estimate-real"]])
def test_offline_modes_skip_the_configuration_loader(monkeypatch, capsys, args):
    validation = tool_calling_validation

    def forbidden(*args, **kwargs):
        pytest.fail("O modo offline tentou carregar a configuração local.")

    monkeypatch.setattr(validation, "load_settings", forbidden)
    assert validation.main(args) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["aprovado"] is True


def test_real_mode_hides_unknown_configuration_error_details(monkeypatch, capsys):
    validation = tool_calling_validation

    def fail(*args, **kwargs):
        raise config.ConfigurationError("detalhe fictício sensível")

    monkeypatch.setattr(validation.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(validation, "load_settings", fail)
    assert validation.main(["--execute-real"]) == 2
    captured = capsys.readouterr()
    assert "Configuração incompatível" in captured.err
    assert "sensível" not in captured.err
