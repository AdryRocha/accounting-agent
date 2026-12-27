"""Agent Loop determinístico sobre decisões injetadas, sem acesso à API."""

from collections.abc import Callable, Mapping
from typing import Protocol, TypeVar
from uuid import uuid4

from langchain_core.messages import AIMessage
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
from accounting_agent.llm.tool_calling import ToolModelReply, ToolTurn, tool_result
from accounting_agent.schemas import (
    AgentDecision,
    ClarifyDecision,
    FinalizeDecision,
    LookupDecision,
    ProposalDecision,
)
from accounting_agent.tools import accounting
from accounting_agent.tools.contracts import ReverseEntryArguments
from accounting_agent.tools.registry import AcademicReversalDecision, BalanceDecision, ReversalDecision, ToolDecision

DecisionReply = AgentDecision | StructuredResult[AgentDecision] | Mapping[str, object]
Decider = Callable[[DecisionContext], DecisionReply]
DecisionPreparer = Callable[[DecisionContext], PreparedCall[ModelReply[AgentDecision] | ToolModelReply]]


class MeteredReply(Protocol):
    """Resposta bruta com metadados de consumo, antes de interpretar o conteúdo."""

    @property
    def raw(self) -> AIMessage: ...


Reply = TypeVar("Reply", bound=MeteredReply)

# O cenário em memória comporta um único lançamento original por execução.
_ORIGINAL_ENTRY_NUMBER = 1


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


def _action_key(decision: ToolDecision) -> tuple:
    """Compara os argumentos operacionais, sem a redação da evidência."""
    if isinstance(decision, LookupDecision):
        return decision.action, decision.arguments.account_code
    if isinstance(decision, ProposalDecision):
        args = decision.arguments
        return decision.action, args.debit_code, args.credit_code, args.amount
    if isinstance(decision, BalanceDecision):
        return decision.action, decision.arguments.account_code
    if isinstance(decision, ReversalDecision):
        return decision.action, decision.arguments.entry_id
    if isinstance(decision, AcademicReversalDecision):
        return decision.action, decision.arguments.numero_lancamento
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
        if not self._before_tools(state):
            return state
        previous_key = None
        repetition_count = 0
        while state.iterations < self._policy.max_iterations:
            serialized = None
            key = None
            progressed = False
            turn = None
            call_id = None
            try:
                reply = self._next_reply(state)
                if state.status != AgentStatus.RUNNING:
                    return state
                if isinstance(reply, ToolTurn):
                    turn = reply
                    if turn.fatal or self._reuses_call_id(state, turn):
                        self._record(state, turn.error or "identificador_reutilizado", error=True)
                        self._stop(state, StopReason.INVALID_TOOL_PROTOCOL)
                        return state
                    if turn.calls:
                        state.tool_messages.append(turn.assistant_message())
                    if turn.error is not None:
                        for failed_id, _ in turn.calls:
                            state.tool_messages.append(tool_result(failed_id, turn.error, error=True))
                        raise RecoverableDecisionError(turn.error)
                    assert turn.decision is not None
                    decision = turn.decision
                    call_id = turn.calls[0][0]
                else:
                    validated = _validate_reply(reply)
                    serialized = validated.model_dump_json()
                    decision = validated.decision
                key = _action_key(decision)
                if turn is not None and self._records_native_decision(state):
                    serialized = decision.model_dump_json()
                observation, progressed = self._execute(state, decision, native=turn is not None)
                if call_id is not None:
                    if state.status == AgentStatus.PAUSED:
                        state.pending_tool_call_id = call_id
                    else:
                        result = "esclarecimento_solicitado" if isinstance(decision, ClarifyDecision) else observation
                        state.tool_messages.append(tool_result(call_id, result))
            except (ValidationError, RecoverableDecisionError, accounting.AccountingToolError) as error:
                state.consecutive_errors += 1
                observation = (
                    "Decisão inválida. Confira a ação, seus argumentos e os códigos contábeis."
                    if isinstance(error, ValidationError) else str(error)
                )
                if call_id is not None:
                    if isinstance(error, accounting.TemporaryReadError):
                        observation = "falha_temporaria_de_consulta"
                    elif isinstance(error, accounting.AccountingToolError):
                        observation = error.public_code
                    else:
                        observation = "acao_rejeitada"
                    state.tool_messages.append(tool_result(call_id, observation, error=True))
                self._record(state, observation, serialized, error=True)
            except Exception as error:
                if call_id is not None:
                    state.tool_messages.append(tool_result(call_id, "falha_interna", error=True))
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

    @staticmethod
    def _reuses_call_id(state: AgentState, turn: ToolTurn) -> bool:
        completed = {getattr(message, "tool_call_id", None) for message in state.tool_messages}
        return any(call_id in completed for call_id, _ in turn.calls)

    def _before_tools(self, state: AgentState) -> bool:
        return True

    def _records_native_decision(self, state: AgentState) -> bool:
        return False

    def _next_reply(self, state: AgentState) -> DecisionReply | ToolTurn | None:
        if self._prepare_decision is None:
            state.iterations += 1
            assert self._decider is not None
            return self._decider(state.context())

        response = self._metered_invoke(
            state, lambda: self._prepare_decision(state.context(next_iteration=True)),
        )
        return response.parse() if response is not None else None

    def _metered_invoke(
        self, state: AgentState, prepare: Callable[[], PreparedCall[Reply]],
    ) -> Reply | None:
        """Aplica a mesma política de admissão e medição em cada chamada ao modelo."""
        usage = state.budget_usage
        assert usage is not None
        try:
            call = prepare()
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
        return response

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
        call_id, state.pending_tool_call_id = state.pending_tool_call_id, None
        if not approved:
            if call_id is not None:
                state.tool_messages.append(tool_result(call_id, "proposta_rejeitada", error=True))
            self._record(state, "Proposta rejeitada pela supervisão humana.")
            self._stop(state, StopReason.APPROVAL_REJECTED)
            return True

        try:
            if isinstance(request.proposal, accounting.SimulatedReversal):
                if state.registered_reversal is not None or state.registered_entry is None or (
                    state.registered_entry_id != request.proposal.original_entry_id
                ):
                    raise accounting.AccountingToolError("Original indisponível para estorno.")
                state.registered_reversal = request.proposal
                result = f"Estorno fictício registrado. Identificador: {request.proposal.entry_id}."
            else:
                result = self._register_entry(state, request.proposal, native=call_id is not None)
        except Exception as error:
            if call_id is not None:
                state.tool_messages.append(tool_result(call_id, "falha_no_registro_aprovado", error=True))
            self._record(state, f"Falha no registro aprovado: {type(error).__name__}.", error=True)
            self._stop(state, StopReason.FATAL_ERROR)
            return False
        if call_id is not None:
            state.tool_messages.append(tool_result(call_id, result))
        self._record(
            state, f"Aprovação humana recebida. {result}" if call_id is not None
            else "Aprovação humana recebida. Lançamento fictício registrado.",
        )
        state.consecutive_errors = 0
        state.status = AgentStatus.READY
        state.stop_reason = None
        return True

    @staticmethod
    def _register_entry(state: AgentState, proposal: accounting.SimulatedEntry, *, native: bool) -> str:
        state.registered_entry = accounting.register_entry(proposal, state.registered_entry)
        # A identidade do lançamento pertence à execução, não ao modelo.
        state.registered_entry_id = state.operation_id
        result = f"Lançamento fictício registrado. Identificador: {state.registered_entry_id}."
        if native:
            result += f" Número do lançamento: {_ORIGINAL_ENTRY_NUMBER}."
        return result

    @staticmethod
    def _pause(state: AgentState, proposal: accounting.SimulatedEntry | accounting.SimulatedReversal) -> None:
        state.pending_approval = ApprovalRequest(uuid4().hex, proposal)
        state.status = AgentStatus.PAUSED
        state.stop_reason = StopReason.AWAITING_APPROVAL

    def _execute(self, state: AgentState, decision: ToolDecision, *, native: bool = False) -> tuple[str, bool]:
        if isinstance(decision, LookupDecision):
            code = decision.arguments.account_code
            if native:
                name = accounting.retry_safe_read(lambda: accounting.lookup_account(code))
            else:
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
                self._pause(state, proposal)
                return "Proposta aguardando aprovação humana.", True
            result = self._register_entry(state, proposal, native=native)
            return (result if native else "Lançamento fictício registrado."), True

        if isinstance(decision, BalanceDecision):
            code = decision.arguments.account_code
            balance = accounting.retry_safe_read(lambda: accounting.lookup_balance(code, state.fictitious_balances))
            return f"Saldo fictício informado para {code}: {balance}.", False

        if isinstance(decision, AcademicReversalDecision):
            entry_id = state.registered_entry_id
            if decision.arguments.numero_lancamento != _ORIGINAL_ENTRY_NUMBER or entry_id is None:
                raise accounting.AccountingToolError("Lançamento original não encontrado.")
            decision = ReversalDecision(arguments=ReverseEntryArguments(
                entry_id=entry_id, reason=decision.arguments.motivo,
            ))

        if isinstance(decision, ReversalDecision):
            args = decision.arguments
            reversal = accounting.prepare_reversal(
                state.registered_entry, state.registered_entry_id, args.entry_id,
                args.reason, uuid4().hex, state.registered_reversal,
            )
            state.proposal = reversal
            # Estornos sempre exigem aprovação, inclusive no modo didático.
            self._pause(state, reversal)
            return "Estorno aguardando aprovação humana.", True

        if isinstance(decision, ClarifyDecision):
            self._stop(state, StopReason.CLARIFICATION_NEEDED)
            return decision.arguments.question, False

        if not isinstance(decision, FinalizeDecision):
            raise accounting.AccountingToolError("Ação indisponível neste fluxo.")
        accounting.confirm_completion(state.registered_entry)
        if native and state.expects_reversal and state.registered_reversal is None:
            raise accounting.AccountingToolError("O estorno requerido ainda não foi registrado.")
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
