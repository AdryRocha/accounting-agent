"""Verifica catálogo, envelopes e correlação sem chamar o provedor."""

from langchain_core.messages import AIMessage
from langchain_core.utils.function_calling import convert_to_openai_tool

from accounting_agent.llm.tool_calling import parse_tool_turn, tool_result
from accounting_agent.tools.registry import TOOLS


def call(name, args=None, call_id="call_1"):
    return {"name": name, "args": args or {}, "id": call_id}


def test_registry_separates_reads_and_writes_and_converts_to_strict():
    assert {name for name, spec in TOOLS.items() if spec.kind == "read"} == {
        "consultar_plano_de_contas", "consultar_saldo",
    }
    assert {name for name, spec in TOOLS.items() if spec.kind == "write"} == {
        "registrar_lancamento", "estorno",
    }
    for spec in TOOLS.values():
        function = convert_to_openai_tool(spec.definition(), strict=True)["function"]
        assert function["strict"] is True
        assert function["parameters"]["additionalProperties"] is False


def test_valid_call_uses_the_registered_contract():
    turn = parse_tool_turn(AIMessage(content="", tool_calls=[
        call("consultar_plano_de_contas", {"account_code": "1.1.01"}),
    ]))
    assert turn.decision.action == "lookup_account"
    assert turn.assistant_message().tool_calls[0]["id"] == "call_1"


def test_invalid_turns_are_sanitized_and_correlatable():
    for name, args, error in (
        ("nome_privado", {}, "ferramenta_inexistente"),
        ("consultar_saldo", {"account_code": "entrada_privada"}, "argumentos_invalidos"),
    ):
        turn = parse_tool_turn(AIMessage(content="texto_privado", tool_calls=[call(name, args)]))
        assert turn.decision is None and turn.error == error
        assert "privad" not in turn.assistant_message().model_dump_json()
        result = tool_result(turn.calls[0][0], turn.error, error=True)
        assert result.status == "error" and result.tool_call_id == "call_1"


def test_missing_duplicate_and_multiple_ids_prevent_execution():
    assert parse_tool_turn(AIMessage(content="texto")).error == "chamada_ausente"
    first = call("finalizar")
    assert parse_tool_turn(AIMessage(content="", tool_calls=[call("finalizar", call_id=None)])).fatal
    assert parse_tool_turn(AIMessage(content="", tool_calls=[first, first])).fatal
    extra = call("finalizar", call_id="call_2")
    turn = parse_tool_turn(AIMessage(content="", tool_calls=[first, extra]))
    assert turn.decision is None and turn.error == "multiplas_chamadas"
    assert len(turn.calls) == 2


def test_malformed_json_uses_an_error_with_original_id():
    raw = AIMessage(content="", invalid_tool_calls=[
        {"id": "call_1", "name": "consultar_saldo", "args": "{", "error": "valor privado"},
    ])
    turn = parse_tool_turn(raw)
    assert turn.error == "chamada_malformada"
    assert turn.calls == (("call_1", "consultar_saldo"),)
