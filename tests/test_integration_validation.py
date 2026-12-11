"""Verifica o executável integrado sem acesso a credenciais ou à rede."""

from dataclasses import replace
from decimal import Decimal
import importlib
import json
import socket

from langchain_core.messages import AIMessage
from langchain_openai import ChatOpenAI
import pytest

from accounting_agent import config
from accounting_agent.llm import integration_validation as validation
from accounting_agent.llm.budget import PreparedCall
from accounting_agent.llm.structured import ModelReply
from accounting_agent.tools import accounting

METADATA = {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120}
PRIVATE_TEXT = "MARCADOR_FICTICIO_PRIVADO"


@pytest.fixture(autouse=True)
def block_external_access(monkeypatch):
    """Falha o teste se algum caminho tentar ler configuração ou abrir conexão."""
    def forbidden(*args, **kwargs):
        pytest.fail("Acesso externo inesperado no teste offline.")

    monkeypatch.setattr(config, "load_dotenv", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(ChatOpenAI, "_generate", forbidden)


def test_import_does_not_load_settings_or_run_agent(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("Efeito colateral durante importação.")

    with monkeypatch.context() as scoped:
        scoped.setattr(config, "load_settings", forbidden)
        scoped.setattr(validation.AgentLoop, "run", forbidden)
        importlib.reload(validation)
        assert capsys.readouterr().out == ""
    importlib.reload(validation)


def test_default_cli_runs_once_offline_with_expected_limits(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("O modo offline tentou usar a configuração ou o adaptador real.")

    monkeypatch.setattr(validation, "load_settings", forbidden)
    monkeypatch.setattr(validation, "prepare_decision", forbidden)
    records = []
    original = accounting.register_entry

    def record(proposal, existing):
        records.append(proposal)
        return original(proposal, existing)

    monkeypatch.setattr(accounting, "register_entry", record)
    assert validation.main([]) == 0
    configuration, *attempts, result = map(json.loads, capsys.readouterr().out.splitlines())

    assert configuration["modo"] == "offline"
    assert configuration["métricas"] == "simuladas"
    assert configuration["modelo"] == "gpt-6-luna"
    assert (configuration["execuções"], configuration["máx_chamadas"], configuration["máx_iterações"]) == (1, 6, 6)
    assert (configuration["máx_saída"], configuration["timeout_s"], configuration["retentativas"]) == (300, 30, 0)
    assert (configuration["orçamento_usd"], configuration["política"]) == ("0.01", "didatico")
    assert [row["ação"]["tipo"] for row in attempts] == [
        "lookup_account", "lookup_account", "propose_entry", "finalize",
    ]
    assert [row["ação"]["conta"] for row in attempts[:2]] == ["4.1.05", "1.1.01"]
    assert all(row["validação"] == "aceita" for row in attempts)
    assert [row["entrada_prevista"] for row in attempts] == [5048, 5283, 5500, 5976]
    assert [row["entrada_observada"] for row in attempts] == [130, 160, 200, 230]
    assert [row["saída_observada"] for row in attempts] == [20, 20, 46, 14]
    assert result["motivo"] == "concluido"
    assert result["validação_integrada"] == "aprovada"
    assert result["lançamento"]["valor_brl"] == "890.00"
    assert result["lançamento_existente"] is True
    assert len(records) == 1 and records[0].facts == validation.FACTS
    assert result["tokens_totais_observados"] == 820
    assert Decimal(result["custo_estimado_conhecido_usd"]) == Decimal("0.000122")
    assert Decimal(attempts[-1]["saldo_estimado_usd"]) == Decimal("0.009878")


def test_only_full_flag_selects_real_mode_at_argument_parsing():
    assert not validation._parse_args([]).execute_real
    assert validation._parse_args(["--execute-real"]).execute_real
    with pytest.raises(SystemExit, match="2"):
        validation._parse_args(["--execute"])


@pytest.mark.parametrize("change", [
    {"model": "outro-modelo"}, {"max_tokens": 301}, {"timeout": 60},
])
def test_external_settings_must_match_limits(change):
    settings = config.Settings("fake-test-key", "gpt-6-luna", 300, 30)
    validation._validate_settings(settings)
    with pytest.raises(config.ConfigurationError, match="300 tokens"):
        validation._validate_settings(replace(settings, **change))


def action(kind, **arguments):
    return {"decision": {"action": kind, "arguments": arguments}}


def mock_preparer(payloads, *, metadata=METADATA, estimate=100, model="gpt-6-luna", max_tokens=300):
    pending = iter(payloads)
    invoked = []

    def prepare(context):
        def invoke():
            invoked.append(context.iteration)
            raw = AIMessage(
                content=json.dumps(next(pending)),
                usage_metadata=metadata,
                additional_kwargs={"internal": PRIVATE_TEXT},
            )
            return ModelReply(raw, lambda: validation._parse_simulated(raw))

        return PreparedCall(model, estimate, max_tokens, invoke)

    return prepare, invoked


@pytest.mark.parametrize("options", [{"model": "outro-modelo"}, {"max_tokens": 301}])
def test_incompatible_prepared_call_is_blocked_before_invocation(options):
    prepare, invoked = mock_preparer([], **options)
    _, attempt, result = validation.run_validation(prepare, mode="offline")

    assert invoked == []
    assert attempt["chamada"] is None
    assert attempt["erro"] == "Falha antes do envio."
    assert result["chamadas"] == 0 and result["motivo"] == "falha_fatal"


def test_invalid_responses_keep_usage_without_leaking_unvalidated_text():
    prepare, invoked = mock_preparer([action("invalid", question=PRIVATE_TEXT)] * 2)
    _, *attempts, result = validation.run_validation(prepare, mode="offline")

    assert invoked == [1, 2]
    assert all(row["validação"] == "rejeitada" and row["ação"] is None for row in attempts)
    assert result["tokens_totais_observados"] == 240
    assert result["motivo"] == "erros_repetidos"
    assert PRIVATE_TEXT not in json.dumps(attempts)


def test_valid_clarification_does_not_echo_free_text():
    prepare, _ = mock_preparer([action("request_clarification", question=PRIVATE_TEXT)])
    _, attempt, result = validation.run_validation(prepare, mode="offline")

    assert attempt["validação"] == "aceita"
    assert attempt["observação"] == "Esclarecimento solicitado."
    assert PRIVATE_TEXT not in json.dumps(attempt)
    assert result["motivo"] == "informacoes_insuficientes"


def test_unknown_consumption_is_visible_and_blocks_further_calls():
    prepare, invoked = mock_preparer([action("finalize")], metadata=None)
    _, attempt, result = validation.run_validation(prepare, mode="offline")

    assert invoked == [1]
    assert attempt["entrada_observada"] is attempt["saída_observada"] is None
    assert attempt["validação"] == "não avaliada"
    assert result["saldo_estimado_usd"] is None
    assert result["chamadas_com_consumo_desconhecido"] == 1
    assert result["motivo"] == "consumo_desconhecido"


def test_budget_block_preserves_estimate_and_does_not_count_a_call():
    prepare, invoked = mock_preparer([], estimate=200_000)
    _, attempt, result = validation.run_validation(prepare, mode="offline")

    assert invoked == []
    assert attempt["entrada_prevista"] == 200_000
    assert attempt["chamada"] is None
    assert result["motivo"] == "limite_de_orcamento"
    assert result["chamadas"] == result["iterações"] == 0
    assert result["lançamento_existente"] is False


def test_iteration_limit_prevents_seventh_call():
    first = action("lookup_account", account_code="4.1.05")
    second = action("lookup_account", account_code="1.1.01")
    prepare, invoked = mock_preparer([first, second] * 3)
    _, *attempts, result = validation.run_validation(prepare, mode="offline")

    assert len(invoked) == len(attempts) == result["chamadas"] == 6
    assert result["motivo"] == "limite_de_iteracoes"
    assert result["validação_integrada"] == "não aprovada"


def test_report_distinguishes_schema_acceptance_and_rejected_finalization():
    prepare, _ = mock_preparer([action("finalize")] * 2)
    _, attempt, _, result = validation.run_validation(prepare, mode="offline")

    assert attempt["validação"] == "aceita"
    assert attempt["observação"] == "Ação rejeitada pelo loop."
    assert attempt["erro"] == "Ação rejeitada pelas regras da execução."
    assert result["lançamento"] is None
    assert result["validação_integrada"] == "não aprovada"
