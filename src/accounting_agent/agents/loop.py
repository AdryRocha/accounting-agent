"""Agent Loop determinístico sobre decisões injetadas, sem acesso à API."""

from collections.abc import Callable, Mapping
from uuid import uuid4

from pydantic import ValidationError

from accounting_agent.agents.state import (
    AgentState,
    AgentStatus,
    ApprovalRequest,
    DecisionContext,
    HistoryEvent,
    LoopPolicy,
    StopReason,
)
from accounting_agent.llm.budget import BudgetPolicy, BudgetUsage, PreparedCall
from accounting_agent.llm.structured import ModelReply, StructuredResult
from accounting_agent.schemas import (
    AgentDecision,
    ClarifyDecision,
    FinalizeDecision,
    LookupDecision,
    ProposalDecision,
)
from accounting_agent.tools import accounting

Decision = LookupDecision | ProposalDecision | ClarifyDecision | FinalizeDecision
DecisionReply = AgentDecision | StructuredResult[AgentDecision] | Mapping[str, object]
Decider = Callable[[DecisionContext], DecisionReply]
DecisionPreparer = Callable[[DecisionContext], PreparedCall[ModelReply[AgentDecision]]]


class RecoverableDecisionError(ValueError):
    """Falha do decisor que permite tentar novamente."""


def _validate_reply(reply: DecisionReply | None) -> AgentDecision:
    if isinstance(reply, StructuredResult):
        if reply.parsed is None or reply.validation_error is not None:
            raise RecoverableDecisionError("O decisor não produziu uma ação estruturada válida.")
        reply = reply.parsed
    if isinstance(reply, AgentDecision):
        # Revalida inclusive modelos que tenham sido alterados após a criação.
        reply = reply.model_dump()
    return AgentDecision.model_validate(reply)


def _action_key(decision: Decision) -> tuple:
    """Compara os argumentos operacionais, sem a redação da evidência."""
    if isinstance(decision, LookupDecision):
        return decision.action, decision.arguments.account_code
    if isinstance(decision, ProposalDecision):
        args = decision.arguments
        return decision.action, args.debit_code, args.credit_code, args.amount
    return (decision.action,)


class AgentLoop:
    """Executa ações simuladas e recebe aprovações por um canal separado."""

    def __init__(
        self,
        decider: Decider | None = None,
        *,
        policy: LoopPolicy | None = None,
        prepare_decision: DecisionPreparer | None = None,
        budget: BudgetPolicy | None = None,
    ) -> None:
        if prepare_decision is None:
            if decider is None or budget is not None:
                raise ValueError("Informe um decisor simulado ou um preparador com orçamento.")
        elif decider is not None:
            raise ValueError("Use apenas o preparador na execução com orçamento.")
        self._decider = decider
        self._prepare_decision = prepare_decision
        self._budget_policy = (budget or BudgetPolicy()) if prepare_decision is not None else None
        self._policy = policy if policy is not None else LoopPolicy()

    def run(self, state: AgentState) -> AgentState:
        """Executa até uma parada, preservando o total de iterações na retomada."""
        if state.status != AgentStatus.READY:
            return state
        if state.budget_usage is None and self._budget_policy is not None:
            state.budget_usage = BudgetUsage(self._budget_policy)
        if state.budget_usage is not None and state.budget_usage.policy != self._budget_policy:
            raise ValueError("Preserve a política de orçamento da execução ao retomá-la.")
        state.status = AgentStatus.RUNNING
        previous_key = None
        repetition_count = 0
        while state.iterations < self._policy.max_iterations:
            serialized = None
            key = None
            progressed = False
            try:
                reply = self._next_reply(state)
                if state.status != AgentStatus.RUNNING:
                    return state
                validated = _validate_reply(reply)
                serialized = validated.model_dump_json()
                key = _action_key(validated.decision)
                observation, progressed = self._execute(state, validated.decision)
            except (ValidationError, RecoverableDecisionError, accounting.AccountingToolError) as error:
                state.consecutive_errors += 1
                observation = (
                    "Decisão inválida. Confira a ação, seus argumentos e os códigos contábeis."
                    if isinstance(error, ValidationError) else str(error)
                )
                self._record(state, observation, serialized, error=True)
            except Exception as error:
                # Registra o tipo sem propagar possíveis dados externos da exceção.
                self._record(state, f"Falha fatal: {type(error).__name__}.", serialized, error=True)
                self._stop(state, StopReason.FATAL_ERROR)
                return state
            else:
                state.consecutive_errors = 0
                self._record(state, observation, serialized)

            if state.status != AgentStatus.RUNNING:
                return state
            if state.consecutive_errors >= self._policy.error_limit:
                self._stop(state, StopReason.REPEATED_ERRORS)
                return state

            if progressed or key is None:
                previous_key, repetition_count = None, 0
            else:
                repetition_count = repetition_count + 1 if key == previous_key else 1
                previous_key = key
                if repetition_count >= self._policy.repetition_limit:
                    self._stop(state, StopReason.NO_PROGRESS)
                    return state

        self._stop(state, StopReason.ITERATION_LIMIT)
        return state

    def _next_reply(self, state: AgentState) -> DecisionReply | None:
        if self._prepare_decision is None:
            state.iterations += 1
            assert self._decider is not None
            return self._decider(state.context())

        usage = state.budget_usage
        assert usage is not None
        try:
            call = self._prepare_decision(state.context(next_iteration=True))
            permitted = usage.permits(call)
        except Exception as error:
            # A preparação é local. Erros aqui não contam como tentativas de envio.
            state.iterations += 1
            if isinstance(error, RecoverableDecisionError):
                raise
            self._record(state, f"Falha antes do envio: {type(error).__name__}.", error=True)
            self._stop(state, StopReason.FATAL_ERROR)
            return None
        if not permitted:
            self._record(state, "Chamada bloqueada pela estimativa preventiva de orçamento.")
            self._stop(state, StopReason.BUDGET_LIMIT)
            return None

        state.iterations += 1
        try:
            response = call.invoke()
            metadata = response.raw.usage_metadata
        except Exception as error:
            usage.observe(None)
            self._record(state, f"Consumo desconhecido após tentativa: {type(error).__name__}.", error=True)
            self._stop(state, StopReason.UNKNOWN_USAGE)
            return None

        # A resposta já pode ter custo mesmo que o JSON ou a futura ação sejam inválidos.
        usage.observe(metadata)
        if usage.unknown_calls:
            self._record(state, "Metadados ausentes ou inválidos. Consumo desconhecido.", error=True)
            self._stop(state, StopReason.UNKNOWN_USAGE)
            return None
        if usage.remaining_usd == 0:
            self._record(state, "Limite de orçamento atingido após a chamada.")
            self._stop(state, StopReason.BUDGET_LIMIT)
            return None
        return response.parse()

    def resolve_approval(self, state: AgentState, request_id: str, *, approved: bool) -> bool:
        """Consome apenas a decisão humana vinculada à solicitação pendente."""
        request = state.pending_approval
        if (
            type(approved) is not bool
            or state.status != AgentStatus.PAUSED
            or request is None
            or request.request_id != request_id
            or request.proposal != state.proposal
        ):
            return False
        state.pending_approval = None
        if not approved:
            self._record(state, "Proposta rejeitada pela supervisão humana.")
            self._stop(state, StopReason.APPROVAL_REJECTED)
            return True

        try:
            state.registered_entry = accounting.register_entry(request.proposal, state.registered_entry)
        except Exception as error:
            self._record(state, f"Falha no registro aprovado: {type(error).__name__}.", error=True)
            self._stop(state, StopReason.FATAL_ERROR)
            return False
        self._record(state, "Aprovação humana recebida. Lançamento fictício registrado.")
        state.consecutive_errors = 0
        state.status = AgentStatus.READY
        state.stop_reason = None
        return True

    def _execute(self, state: AgentState, decision: Decision) -> tuple[str, bool]:
        if isinstance(decision, LookupDecision):
            code = decision.arguments.account_code
            name = accounting.lookup_account(code)
            progressed = code not in state.consulted_accounts
            state.consulted_accounts[code] = name
            return f"Conta consultada: {code} — {name}.", progressed

        if isinstance(decision, ProposalDecision):
            if state.registered_entry is not None:
                raise accounting.AccountingToolError("A operação já possui lançamento registrado.")
            proposal = accounting.prepare_entry(
                decision.arguments, state.objective, state.facts, set(state.consulted_accounts),
            )
            state.proposal = proposal
            if self._policy.requires_approval(proposal.facts.amount):
                state.pending_approval = ApprovalRequest(uuid4().hex, proposal)
                state.status = AgentStatus.PAUSED
                state.stop_reason = StopReason.AWAITING_APPROVAL
                return "Proposta aguardando aprovação humana.", True
            state.registered_entry = accounting.register_entry(proposal, state.registered_entry)
            return "Lançamento fictício registrado.", True

        if isinstance(decision, ClarifyDecision):
            self._stop(state, StopReason.CLARIFICATION_NEEDED)
            return decision.arguments.question, False

        accounting.confirm_completion(state.registered_entry)
        self._stop(state, StopReason.COMPLETED)
        return "Resultado confirmado. Execução concluída.", True

    @staticmethod
    def _record(
        state: AgentState, observation: str, decision: str | None = None, *, error: bool = False
    ) -> None:
        state.history.append(HistoryEvent(state.iterations, decision, observation, error))

    @staticmethod
    def _stop(state: AgentState, reason: StopReason) -> None:
        state.status = AgentStatus.STOPPED
        state.stop_reason = reason
