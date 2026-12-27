"""Estado em memória e contexto de leitura entregue ao decisor."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING
from uuid import uuid4

from accounting_agent.llm.budget import BudgetUsage
from accounting_agent.schemas import parse_money
from accounting_agent.tools.accounting import OperationFacts, SimulatedEntry, SimulatedReversal

if TYPE_CHECKING:
    from langchain_core.messages import AIMessage, ToolMessage


class ApprovalMode(StrEnum):
    """Políticas disponíveis para o registro fictício."""

    DIDACTIC = "didatico"
    SUPERVISED = "supervisionado"


class AgentStatus(StrEnum):
    """Estado operacional do agente."""

    READY = "pronto"
    RUNNING = "executando"
    PAUSED = "pausado"
    STOPPED = "encerrado"


class StopReason(StrEnum):
    """Motivos explícitos de pausa ou encerramento."""

    COMPLETED = "concluido"
    ITERATION_LIMIT = "limite_de_iteracoes"
    NO_PROGRESS = "sem_progresso"
    REPEATED_ERRORS = "erros_repetidos"
    AWAITING_APPROVAL = "aguardando_aprovacao"
    CLARIFICATION_NEEDED = "informacoes_insuficientes"
    APPROVAL_REJECTED = "aprovacao_rejeitada"
    FATAL_ERROR = "falha_fatal"
    BUDGET_LIMIT = "limite_de_orcamento"
    UNKNOWN_USAGE = "consumo_desconhecido"
    INVALID_TOOL_PROTOCOL = "protocolo_de_ferramenta_invalido"
    INVALID_PLAN = "plano_invalido"


@dataclass(frozen=True)
class LoopPolicy:
    """Limites configuráveis e política de aprovação do G02.2."""

    max_iterations: int = 6
    repetition_limit: int = 2
    error_limit: int = 2
    approval_limit: Decimal = Decimal("10000.00")
    approval_mode: ApprovalMode = ApprovalMode.DIDACTIC

    def __post_init__(self) -> None:
        for value in (self.max_iterations, self.repetition_limit, self.error_limit):
            if type(value) is not int or value < 1:
                raise ValueError("Os limites do loop devem ser inteiros positivos.")
        object.__setattr__(self, "approval_mode", ApprovalMode(self.approval_mode))
        object.__setattr__(self, "approval_limit", parse_money(self.approval_limit))

    def requires_approval(self, amount: Decimal) -> bool:
        """Aplica a política ao valor de um lançamento validado."""
        return self.approval_mode == ApprovalMode.SUPERVISED or amount > self.approval_limit


@dataclass(frozen=True)
class HistoryEvent:
    """Uma decisão serializada e sua observação, ou um evento humano."""

    iteration: int
    decision: str | None
    observation: str
    error: bool = False


@dataclass(frozen=True)
class ApprovalRequest:
    """Identifica unicamente a proposta imutável aguardando aprovação."""

    request_id: str
    proposal: SimulatedEntry | SimulatedReversal


@dataclass(frozen=True)
class DecisionContext:
    """Cópia de leitura da parte do estado usada pelo decisor."""

    objective: str
    facts: OperationFacts | None
    history: tuple[HistoryEvent, ...]
    iteration: int
    consulted_accounts: tuple[tuple[str, str], ...]
    proposal: SimulatedEntry | SimulatedReversal | None
    registered_entry: SimulatedEntry | None
    tool_messages: tuple["AIMessage | ToolMessage", ...] = ()
    expects_reversal: bool = False


@dataclass
class AgentState:
    """Estado de uma operação fictícia durante uma execução local."""

    objective: str
    facts: OperationFacts | None = None
    fictitious_balances: Mapping[str, Decimal] = field(default_factory=dict)
    expects_reversal: bool = False
    operation_id: str = field(default_factory=lambda: uuid4().hex, init=False)
    history: list[HistoryEvent] = field(default_factory=list, init=False)
    iterations: int = field(default=0, init=False)
    consecutive_errors: int = field(default=0, init=False)
    status: AgentStatus = field(default=AgentStatus.READY, init=False)
    stop_reason: StopReason | None = field(default=None, init=False)
    consulted_accounts: dict[str, str] = field(default_factory=dict, init=False)
    proposal: SimulatedEntry | SimulatedReversal | None = field(default=None, init=False)
    registered_entry: SimulatedEntry | None = field(default=None, init=False)
    pending_approval: ApprovalRequest | None = field(default=None, init=False)

    budget_usage: BudgetUsage | None = field(default=None, init=False)
    registered_entry_id: str | None = field(default=None, init=False)
    registered_reversal: SimulatedReversal | None = field(default=None, init=False)
    tool_messages: list["AIMessage | ToolMessage"] = field(default_factory=list, init=False)
    pending_tool_call_id: str | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        # O catálogo de saldos é uma entrada da aplicação, copiada uma vez.
        self.fictitious_balances = MappingProxyType(dict(self.fictitious_balances))

    def context(self, *, next_iteration: bool = False) -> DecisionContext:
        """Expõe dados sem entregar as coleções mutáveis do estado."""
        return DecisionContext(
            self.objective, self.facts, tuple(self.history), self.iterations + int(next_iteration),
            tuple(self.consulted_accounts.items()), self.proposal, self.registered_entry,
            tuple(self.tool_messages), self.expects_reversal,
        )
