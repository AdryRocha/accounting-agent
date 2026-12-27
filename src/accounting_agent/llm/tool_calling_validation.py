"""Valida Function Calling com simulação padrão e modo real supervisionado."""

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
import json
import sys

from langchain_core.messages import AIMessage, ToolMessage

from accounting_agent.agents.loop import AgentLoop
from accounting_agent.agents.state import AgentState, ApprovalMode, DecisionContext, LoopPolicy, StopReason
from accounting_agent.chart_of_accounts import CHART_OF_ACCOUNTS
from accounting_agent.config import ConfigurationError, Settings, load_settings
from accounting_agent.llm.budget import BudgetPolicy, BudgetUsage, PreparedCall
from accounting_agent.llm.tool_calling import ToolModelReply, prepare_tool_decision
from accounting_agent.tools.accounting import OperationFacts, SimulatedEntry

BUDGET = BudgetPolicy()
MAX_OUTPUT_TOKENS = 300
TIMEOUT_SECONDS = 30
MAX_ITERATIONS = 4
REAL_FACTS = OperationFacts("4.1.05", "1.1.01", Decimal("890.00"))
REAL_TOOLS = ("consultar_plano_de_contas", "registrar_lancamento", "pedir_esclarecimento", "finalizar")
REAL_DESCRIPTION = "Paguei a conta de luz fictícia, R$ 890,00, pelo banco."
Preparer = Callable[[DecisionContext], PreparedCall[ToolModelReply]]


def run_offline() -> AgentState:
    """Exercita consulta, aprovação, lançamento, estorno e finalização."""
    state = AgentState(
        "Despesa fictícia de energia.",
        OperationFacts("4.1.05", "1.1.01", Decimal("12.30")),
        {"1.1.01": Decimal("100.00")},
        expects_reversal=True,
    )
    steps = (
        ("consultar_plano_de_contas", {"account_code": "4.1.05"}),
        ("consultar_plano_de_contas", {"account_code": "1.1.01"}),
        ("consultar_saldo", {"account_code": "1.1.01"}),
        ("registrar_lancamento", {
            "debit_code": "4.1.05", "credit_code": "1.1.01", "amount": "12.30",
            "evidence": "Despesa fictícia",
        }),
        ("estornar_lancamento", {"numero_lancamento": 1, "motivo": "Correção fictícia do exercício."}),
        ("finalizar", {}),
    )
    budget = BudgetPolicy()

    def prepare(context: DecisionContext) -> PreparedCall[ToolModelReply]:
        name, args = steps[context.iteration - 1]

        def invoke() -> ToolModelReply:
            return ToolModelReply(AIMessage(
                content="",
                tool_calls=[{"name": name, "args": args, "id": f"sim_{context.iteration}"}],
                usage_metadata={"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
            ))

        return PreparedCall(budget.model, 100, 80, invoke)

    loop = AgentLoop(
        prepare_decision=prepare, budget=budget,
        policy=LoopPolicy(max_iterations=len(steps), approval_mode=ApprovalMode.SUPERVISED),
    )
    loop.run(state)
    while state.pending_approval is not None:
        # As duas respostas humanas fazem parte do roteiro simulado.
        if not loop.resolve_approval(state, state.pending_approval.request_id, approved=True):
            break
        loop.run(state)
    return state


@dataclass
class Attempt:
    """Telemetria de uma preparação, sem respostas ou identificadores brutos."""

    iteration: int
    estimated_input: int | None = None
    projected_cost: Decimal | None = None
    sent: bool = False
    observed_input: int | None = None
    observed_output: int | None = None
    observed_cost: Decimal | None = None

    def record(self) -> dict:
        """Exporta valores sanitizados e distingue bloqueio, envio e uso."""
        return {
            "iteração": self.iteration, "envio": self.sent,
            "entrada_prevista": self.estimated_input,
            "custo_projetado_usd": str(self.projected_cost) if self.projected_cost is not None else None,
            "entrada_observada": self.observed_input, "saída_observada": self.observed_output,
            "custo_estimado_usd": str(self.observed_cost) if self.observed_cost is not None else None,
        }


def run_supervised(
    prepare: Preparer, approve: Callable[[SimulatedEntry], bool],
) -> tuple[AgentState, list[Attempt], bool | None]:
    """Roda o cenário delimitado usando a mesma política para modelo e simulação."""
    attempts: list[Attempt] = []
    state = AgentState(REAL_DESCRIPTION, REAL_FACTS)

    def traced_prepare(context: DecisionContext) -> PreparedCall[ToolModelReply]:
        attempt = Attempt(context.iteration)
        attempts.append(attempt)
        call = prepare(context)
        if call.model != BUDGET.model or call.max_output_tokens != MAX_OUTPUT_TOKENS:
            raise ConfigurationError("Preparação incompatível com o cenário aprovado.")
        attempt.estimated_input = call.estimated_input_tokens
        attempt.projected_cost = BUDGET.estimate_cost(call.estimated_input_tokens, call.max_output_tokens)

        def invoke() -> ToolModelReply:
            attempt.sent = True
            reply = call.invoke()
            # Reutiliza as mesmas regras de integridade das métricas do loop.
            usage = BudgetUsage(BUDGET)
            usage.observe(reply.raw.usage_metadata)
            if not usage.unknown_calls:
                attempt.observed_input = usage.input_tokens
                attempt.observed_output = usage.output_tokens
                attempt.observed_cost = usage.known_cost_usd
            # A lista do cenário permanece obrigatória mesmo em respostas inesperadas.
            return ToolModelReply(reply.raw, REAL_TOOLS)

        return replace(call, invoke=invoke)

    loop = AgentLoop(
        prepare_decision=traced_prepare, budget=BUDGET,
        policy=LoopPolicy(max_iterations=MAX_ITERATIONS, approval_mode=ApprovalMode.SUPERVISED),
    )
    loop.run(state)
    approval = None
    request = state.pending_approval
    if request is not None and isinstance(request.proposal, SimulatedEntry):
        approval = approve(request.proposal) is True
        if loop.resolve_approval(state, request.request_id, approved=approval):
            loop.run(state)
    return state, attempts, approval


def _mock_real_trajectory(settings: Settings) -> Preparer:
    steps = (
        ("consultar_plano_de_contas", {"account_code": REAL_FACTS.debit_code}),
        ("consultar_plano_de_contas", {"account_code": REAL_FACTS.credit_code}),
        ("registrar_lancamento", {
            "debit_code": REAL_FACTS.debit_code, "credit_code": REAL_FACTS.credit_code,
            "amount": str(REAL_FACTS.amount), "evidence": "conta de luz fictícia",
        }),
        ("finalizar", {}),
    )

    def prepare(context: DecisionContext) -> PreparedCall[ToolModelReply]:
        prepared = prepare_tool_decision(context, settings, allowed_tools=REAL_TOOLS)
        name, args = steps[context.iteration - 1]

        def invoke() -> ToolModelReply:
            return ToolModelReply(AIMessage(
                content="", tool_calls=[{"name": name, "args": args, "id": f"call_simulado_{context.iteration:016d}"}],
                usage_metadata={"input_tokens": prepared.estimated_input_tokens,
                                "output_tokens": MAX_OUTPUT_TOKENS,
                                "total_tokens": prepared.estimated_input_tokens + MAX_OUTPUT_TOKENS},
            ))

        # Usa os tamanhos de mensagens e schemas reais, com consumo sintético
        # igual à projeção de entrada e ao teto de saída de cada chamada.
        return replace(prepared, invoke=invoke)

    return prepare


def _human_approval(proposal: SimulatedEntry) -> bool:
    facts = proposal.facts
    print(
        f"Proposta fictícia de R$ {facts.amount:.2f}. "
        f"Débito {facts.debit_code} ({CHART_OF_ACCOUNTS[facts.debit_code]}). "
        f"Crédito {facts.credit_code} ({CHART_OF_ACCOUNTS[facts.credit_code]}).",
        file=sys.stderr,
    )
    print("Digite APROVAR para registrar a proposta em memória. Outra resposta rejeita.", file=sys.stderr)
    try:
        return input().strip() == "APROVAR"
    except (EOFError, KeyboardInterrupt):
        return False


def _report(state: AgentState, attempts: list[Attempt], approval: bool | None, mode: str) -> bool:
    usage = state.budget_usage
    assert usage is not None
    for attempt in attempts:
        print(json.dumps({"tipo": "tentativa", "modo": mode, **attempt.record()}, ensure_ascii=False))
    call_names = {}
    actions = []
    for message in state.tool_messages:
        if isinstance(message, AIMessage):
            call_names.update((call["id"], call["name"]) for call in message.tool_calls)
        elif isinstance(message, ToolMessage):
            # Exporta nome e status, sem conteúdo ou ID fornecido pelo modelo.
            name = call_names[message.tool_call_id]
            actions.append({"ação": name if name in REAL_TOOLS else "fora_do_escopo", "status": message.status})
    completed = (
        state.stop_reason == StopReason.COMPLETED and state.registered_entry is not None
        and state.registered_entry.facts == REAL_FACTS and state.registered_reversal is None
    )
    print(json.dumps({
        "tipo": "resultado", "modo": mode, "modelo": BUDGET.model, "ações": actions,
        "aprovação_humana": None if approval is None else (
            "simulada" if mode == "estimativa_offline" else "concedida" if approval else "rejeitada"
        ),
        "lançamento": state.registered_entry is not None,
        "estorno": state.registered_reversal is not None,
        "motivo": state.stop_reason, "chamadas": usage.calls,
        "entrada_observada": usage.input_tokens, "saída_observada": usage.output_tokens,
        "consumo_desconhecido": usage.unknown_calls,
        "custo_estimado_conhecido_usd": str(usage.known_cost_usd),
        "soma_projetada_usd": str(sum((a.projected_cost or Decimal(0)) for a in attempts)),
        "aprovado": completed,
    }, ensure_ascii=False))
    return completed


def _validate_real_settings(settings: Settings) -> None:
    """Confere os parâmetros fixos do cenário antes de preparar o modelo."""
    for parameter, actual, expected in (
        ("OPENAI_MODEL", settings.model, BUDGET.model),
        ("OPENAI_MAX_TOKENS", settings.max_tokens, MAX_OUTPUT_TOKENS),
        ("OPENAI_TIMEOUT_SECONDS", settings.timeout, TIMEOUT_SECONDS),
    ):
        if actual != expected:
            raise ConfigurationError("Parâmetro incompatível.", parameter=parameter)


def main(argv: Sequence[str] | None = None) -> int:
    """Seleciona simulação padrão, estimativa local ou execução autorizada."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--estimate-real", action="store_true", help="Projeta o cenário real sem chamadas.")
    modes.add_argument("--execute-real", action="store_true", help="Exige autorização e terminal interativo.")
    args = parser.parse_args(argv)
    if args.estimate_real:
        settings = Settings("fake-estimate-key", BUDGET.model, MAX_OUTPUT_TOKENS, TIMEOUT_SECONDS)
        execution, attempts, approval = run_supervised(_mock_real_trajectory(settings), lambda _: True)
        return 0 if _report(execution, attempts, approval, "estimativa_offline") else 1
    if args.execute_real:
        if not sys.stdin.isatty():
            print("A execução real exige aprovação em terminal interativo.", file=sys.stderr)
            return 2
        try:
            settings = load_settings(read_dotenv=True)
            _validate_real_settings(settings)
        except ConfigurationError as error:
            # Só mensagens fixas chegam ao terminal, sem valores recebidos.
            descriptions = {
                "OPENAI_API_KEY": "OPENAI_API_KEY ausente.",
                "OPENAI_MODEL": f"OPENAI_MODEL incompatível. Esperado: {BUDGET.model}.",
                "OPENAI_MAX_TOKENS": f"OPENAI_MAX_TOKENS incompatível. Esperado: {MAX_OUTPUT_TOKENS}.",
                "OPENAI_TIMEOUT_SECONDS": f"OPENAI_TIMEOUT_SECONDS incompatível. Esperado: {TIMEOUT_SECONDS}.",
            }
            print(descriptions.get(error.parameter, "Configuração incompatível com a validação real."), file=sys.stderr)
            return 2

        def prepare(context: DecisionContext) -> PreparedCall[ToolModelReply]:
            return prepare_tool_decision(context, settings, allowed_tools=REAL_TOOLS)

        execution, attempts, approval = run_supervised(prepare, _human_approval)
        return 0 if _report(execution, attempts, approval, "real") else 1

    state = run_offline()
    approved = (
        state.stop_reason == StopReason.COMPLETED
        and state.registered_entry is not None and state.registered_reversal is not None
    )
    print(json.dumps({
        "modo": "offline", "métricas": "simuladas",
        "chamadas": state.budget_usage.calls if state.budget_usage else 0,
        "motivo": state.stop_reason,
        "lançamento": state.registered_entry is not None,
        "estorno": state.registered_reversal is not None,
        "aprovado": approved,
    }, ensure_ascii=False))
    return 0 if approved else 1


if __name__ == "__main__":
    raise SystemExit(main())
