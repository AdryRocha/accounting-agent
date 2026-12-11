"""Validação integrada de uma operação fictícia, offline por padrão."""

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
import json

from langchain_core.messages import AIMessage
from pydantic import ValidationError

from accounting_agent.agents.loop import AgentLoop, DecisionPreparer
from accounting_agent.agents.state import AgentState, AgentStatus, ApprovalMode, DecisionContext, LoopPolicy, StopReason
from accounting_agent.chart_of_accounts import CHART_OF_ACCOUNTS
from accounting_agent.config import ConfigurationError, Settings, load_settings
from accounting_agent.llm.budget import BudgetPolicy, BudgetUsage, PreparedCall
from accounting_agent.llm.structured import ModelReply, StructuredResult, prepare_decision
from accounting_agent.schemas import AgentDecision, LookupDecision, ProposalDecision
from accounting_agent.tools.accounting import OperationFacts, SimulatedEntry

DESCRIPTION = "Paguei a conta de luz, R$ 890,00, pelo banco."
FACTS = OperationFacts("4.1.05", "1.1.01", Decimal("890.00"))
BUDGET = BudgetPolicy()
POLICY = LoopPolicy(max_iterations=6, approval_mode=ApprovalMode.DIDACTIC)
MAX_OUTPUT_TOKENS = 300
TIMEOUT_SECONDS = 30


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--execute-real", action="store_true", help="Usa a API após autorização explícita.")
    return parser.parse_args(argv)


def _validate_settings(settings: Settings) -> None:
    if (settings.model, settings.max_tokens, settings.timeout) != (
        BUDGET.model, MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS,
    ):
        raise ConfigurationError("A validação exige gpt-6-luna, 300 tokens de saída e timeout de 30 s.")


def _parse_simulated(raw: AIMessage) -> StructuredResult[AgentDecision]:
    try:
        parsed = AgentDecision.model_validate_json(raw.content)
    except ValidationError:
        return StructuredResult(raw, None, "Resposta simulada inválida.")
    return StructuredResult(raw, parsed)


def _prepare_offline(context: DecisionContext) -> PreparedCall[ModelReply[AgentDecision]]:
    # Projeções de entrada obtidas no ensaio offline do G02.4.1. Uso observado é sintético.
    estimates = (5048, 5283, 5500, 5976)
    decisions = (
        ("lookup_account", {"account_code": FACTS.debit_code}),
        ("lookup_account", {"account_code": FACTS.credit_code}),
        ("propose_entry", {
            "debit_code": FACTS.debit_code, "credit_code": FACTS.credit_code,
            "amount": str(FACTS.amount), "evidence": "conta de luz",
        }),
        ("finalize", {}),
    )
    index = context.iteration - 1

    def invoke() -> ModelReply[AgentDecision]:
        action, arguments = decisions[index]
        input_tokens = (130, 160, 200, 230)[index]
        output_tokens = (20, 20, 46, 14)[index]
        raw = AIMessage(
            content=json.dumps({"decision": {"action": action, "arguments": arguments}}),
            usage_metadata={
                "input_tokens": input_tokens, "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
        )
        return ModelReply(raw, lambda: _parse_simulated(raw))

    return PreparedCall(BUDGET.model, estimates[index], MAX_OUTPUT_TOKENS, invoke)


@dataclass
class _Attempt:
    iteration: int
    estimate: int | None = None
    number: int | None = None
    metadata: dict[str, int | None] | None = None
    validation: str = "não avaliada"
    error: str | None = None


def _facts_record(facts: OperationFacts) -> dict:
    return {
        "débito": f"{facts.debit_code} — {CHART_OF_ACCOUNTS[facts.debit_code]}",
        "crédito": f"{facts.credit_code} — {CHART_OF_ACCOUNTS[facts.credit_code]}",
        "valor_brl": str(facts.amount),
    }


def _entry_record(entry: SimulatedEntry | None) -> dict | None:
    if entry is None:
        return None
    return {**_facts_record(entry.facts), "registro": "fictício, em memória"}


def _event_record(serialized: str | None, failed: bool, *, validation: str) -> tuple[dict | None, str | None]:
    # Reconstrói somente campos operacionais. Textos livres do modelo ficam fora da saída.
    if serialized is None:
        return None, "Decisão rejeitada." if validation == "rejeitada" else None
    decision = AgentDecision.model_validate_json(serialized).decision
    action = {"tipo": decision.action}
    if isinstance(decision, LookupDecision):
        code = decision.arguments.account_code
        action["conta"] = code
        observation = f"Conta consultada: {code} — {CHART_OF_ACCOUNTS[code]}."
    elif isinstance(decision, ProposalDecision):
        args = decision.arguments
        action.update(débito=args.debit_code, crédito=args.credit_code)
        if args.amount == FACTS.amount:
            action["valor_brl"] = str(FACTS.amount)
        if args.evidence in DESCRIPTION:
            action["evidência"] = args.evidence
        observation = "Lançamento fictício registrado em memória."
    elif decision.action == "request_clarification":
        observation = "Esclarecimento solicitado."
    else:
        observation = "Resultado confirmado."
    return action, "Ação rejeitada pelo loop." if failed else observation


def run_validation(prepare: DecisionPreparer, *, mode: str) -> list[dict]:
    """Executa o Agent Loop existente e produz registros sem conteúdo bruto."""
    attempts: list[_Attempt] = []
    sent = 0

    def prepare_with_trace(context: DecisionContext) -> PreparedCall[ModelReply[AgentDecision]]:
        nonlocal sent
        attempt = _Attempt(context.iteration)
        attempts.append(attempt)
        try:
            call = prepare(context)
            if (call.model, call.max_output_tokens) != (BUDGET.model, MAX_OUTPUT_TOKENS):
                raise ConfigurationError("Limites da chamada incompatíveis com a validação.")
        except Exception:
            attempt.error = "Falha antes do envio."
            raise
        attempt.estimate = call.estimated_input_tokens

        def invoke() -> ModelReply[AgentDecision]:
            nonlocal sent
            sent += 1
            attempt.number = sent
            try:
                reply = call.invoke()
                metadata = reply.raw.usage_metadata
                if isinstance(metadata, Mapping):
                    attempt.metadata = {
                        key: metadata[key] if type(metadata[key]) is int else None
                        for key in ("input_tokens", "output_tokens", "total_tokens") if key in metadata
                    }
            except Exception:
                attempt.error = "Falha na tentativa de chamada. Consumo desconhecido."
                raise

            def parse() -> StructuredResult[AgentDecision]:
                try:
                    result = reply.parse()
                except Exception:
                    attempt.error = "Falha ao validar a resposta."
                    attempt.validation = "rejeitada"
                    raise
                attempt.validation = (
                    "aceita" if result.parsed is not None and result.validation_error is None else "rejeitada"
                )
                return result

            return ModelReply(reply.raw, parse)

        return replace(call, invoke=invoke)

    state = AgentLoop(prepare_decision=prepare_with_trace, policy=POLICY, budget=BUDGET).run(
        AgentState(DESCRIPTION, FACTS),
    )
    usage = state.budget_usage
    assert usage is not None
    records = [{
        "tipo": "configuração", "modo": mode, "modelo": BUDGET.model,
        "execuções": 1, "máx_chamadas": POLICY.max_iterations, "máx_iterações": POLICY.max_iterations,
        "máx_saída": MAX_OUTPUT_TOKENS, "timeout_s": TIMEOUT_SECONDS, "retentativas": 0,
        "política": POLICY.approval_mode, "limite_aprovação_brl": str(POLICY.approval_limit),
        "orçamento_usd": str(BUDGET.limit_usd),
        "tarifas_usd_por_milhão": {
            "entrada": str(BUDGET.input_usd_per_million), "saída": str(BUDGET.output_usd_per_million),
            "referência": BUDGET.rate_reference,
        },
        "origem_fatos": "fornecidos explicitamente pela aplicação",
        "fatos": _facts_record(FACTS),
        "métricas": "simuladas" if mode == "offline" else "observadas pelo adaptador",
    }]
    # Reconstitui a evolução para o relatório com a mesma regra de contabilização do loop.
    cumulative = BudgetUsage(BUDGET)
    events = {}
    for event in state.history:
        events.setdefault(event.iteration, event)
    for attempt in attempts:
        if attempt.number is not None:
            old_input, old_output = cumulative.input_tokens, cumulative.output_tokens
            cumulative.observe(attempt.metadata)
            input_tokens = cumulative.input_tokens - old_input if not cumulative.unknown_calls else None
            output_tokens = cumulative.output_tokens - old_output if not cumulative.unknown_calls else None
        else:
            input_tokens = output_tokens = None

        event = events.get(attempt.iteration)
        action, observation = _event_record(
            event.decision if event else None, event.error if event else False,
            validation=attempt.validation,
        )
        error = attempt.error
        if cumulative.unknown_calls and error is None:
            error = "Metadados ausentes ou inválidos. Consumo desconhecido."
        if attempt.number is None and attempt.estimate is not None:
            observation = "Chamada bloqueada antes do envio pelo orçamento."
        elif attempt.validation == "não avaliada" and state.stop_reason == StopReason.BUDGET_LIMIT:
            observation = "Ação bloqueada após contabilização do uso."
        elif event and event.error and attempt.validation == "rejeitada" and error is None:
            error = "Resposta incompatível com o esquema ou a evidência."
        elif event and event.error and error is None:
            error = "Ação rejeitada pelas regras da execução."

        estimate_cost = (
            BUDGET.estimate_cost(attempt.estimate, MAX_OUTPUT_TOKENS) if attempt.estimate is not None else None
        )
        records.append({
            "tipo": "tentativa", "chamada": attempt.number, "iteração": attempt.iteration,
            "entrada_prevista": attempt.estimate,
            "custo_previsto_usd": str(estimate_cost) if estimate_cost is not None else None,
            "entrada_observada": input_tokens, "saída_observada": output_tokens,
            "custo_conhecido_acumulado_usd": str(cumulative.known_cost_usd),
            "saldo_estimado_usd": str(cumulative.remaining_usd) if cumulative.remaining_usd is not None else None,
            "ação": action, "validação": attempt.validation, "observação": observation, "erro": error,
        })

    entry = state.registered_entry
    passed = (
        state.status == AgentStatus.STOPPED and state.stop_reason == StopReason.COMPLETED
        and entry is not None and entry.facts == FACTS
        and {FACTS.debit_code, FACTS.credit_code} <= state.consulted_accounts.keys()
    )
    records.append({
        "tipo": "resultado", "status": state.status, "motivo": state.stop_reason,
        "chamadas": usage.calls, "iterações": state.iterations,
        "entrada_observada": usage.input_tokens, "saída_observada": usage.output_tokens,
        "tokens_totais_observados": usage.input_tokens + usage.output_tokens,
        "custo_estimado_conhecido_usd": str(usage.known_cost_usd),
        "saldo_estimado_usd": str(usage.remaining_usd) if usage.remaining_usd is not None else None,
        "chamadas_com_consumo_desconhecido": usage.unknown_calls,
        "lançamento_existente": entry is not None, "lançamento": _entry_record(entry),
        "validação_integrada": "aprovada" if passed else "não aprovada",
    })
    return records


def main(argv: Sequence[str] | None = None) -> int:
    """Executa uma única modalidade e imprime um objeto JSON por linha."""
    args = _parse_args(argv)
    if args.execute_real:
        try:
            settings = load_settings()
            _validate_settings(settings)
        except ConfigurationError:
            print(json.dumps({
                "tipo": "erro", "modo": "real",
                "erro": "Configuração ausente ou incompatível. Nenhuma chamada iniciada.",
            }, ensure_ascii=False))
            return 2

        def prepare(context: DecisionContext) -> PreparedCall[ModelReply[AgentDecision]]:
            return prepare_decision(context, settings)

        records = run_validation(prepare, mode="real")
    else:
        records = run_validation(_prepare_offline, mode="offline")
    for record in records:
        print(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    return 0 if records[-1]["validação_integrada"] == "aprovada" else 1


if __name__ == "__main__":
    raise SystemExit(main())
