"""Ferramentas determinísticas para um lançamento exclusivamente fictício."""

from collections.abc import Callable, Mapping
from dataclasses import InitVar, dataclass
from decimal import Decimal
from time import sleep
from typing import TypeVar

from accounting_agent.chart_of_accounts import CHART_OF_ACCOUNTS, validate_account_code
from accounting_agent.schemas import EntryProposal, parse_money


class AccountingToolError(ValueError):
    """Falha recuperável de uma ferramenta didática."""

    def __init__(self, message: str, *, public_code: str = "acao_rejeitada") -> None:
        super().__init__(message)
        self.public_code = public_code


class TemporaryReadError(AccountingToolError):
    """Falha transitória sinalizada somente por consultas seguras."""


ReadResult = TypeVar("ReadResult")


def retry_safe_read(read: Callable[[], ReadResult]) -> ReadResult:
    """Repete uma consulta sem efeitos somente após falha transitória tipada."""
    for delay in (0.05, 0.10):
        try:
            return read()
        except TemporaryReadError:
            sleep(delay)
    return read()


@dataclass(frozen=True)
class OperationFacts:
    """Dados estruturados confirmados na origem, fora da decisão do modelo."""

    debit_code: str
    credit_code: str
    amount: Decimal
    chart: InitVar[Mapping[str, str] | None] = None

    def __post_init__(self, chart: Mapping[str, str] | None) -> None:
        if chart is None:
            validate_account_code(self.debit_code)
            validate_account_code(self.credit_code)
        elif not {self.debit_code, self.credit_code} <= chart.keys():
            raise ValueError("Conta inexistente no plano selecionado.")
        if self.debit_code == self.credit_code:
            raise ValueError("As contas de débito e crédito devem ser distintas.")
        object.__setattr__(self, "amount", parse_money(self.amount))


@dataclass(frozen=True)
class SimulatedEntry:
    """Dados imutáveis da proposta ou do lançamento fictício."""

    facts: OperationFacts
    evidence: str


@dataclass(frozen=True)
class SimulatedReversal:
    """Contrapartida integral imutável, vinculada ao lançamento original."""

    entry_id: str
    original_entry_id: str
    facts: OperationFacts
    reason: str


def lookup_balance(code: str, balances: Mapping[str, Decimal]) -> Decimal:
    """Devolve exclusivamente um saldo fictício fornecido pela aplicação."""
    balance = balances.get(code)
    if balance is None:
        raise AccountingToolError("Saldo fictício não informado para esta conta.", public_code="saldo_nao_informado")
    if not isinstance(balance, Decimal) or not balance.is_finite() or balance.as_tuple().exponent < -2:
        raise AccountingToolError("Saldo fictício incompatível com o formato monetário.")
    return balance


def prepare_reversal(
    original: SimulatedEntry | None, original_id: str | None, target: str,
    reason: str, reversal_id: str, existing: SimulatedReversal | None,
) -> SimulatedReversal:
    """Deriva o estorno exclusivamente dos fatos do lançamento confirmado."""
    if original is None or original_id != target:
        raise AccountingToolError("Lançamento original não encontrado.")
    if existing is not None:
        raise AccountingToolError("Lançamento original já estornado.")
    facts = original.facts
    return SimulatedReversal(
        reversal_id, target, OperationFacts(facts.credit_code, facts.debit_code, facts.amount), reason,
    )


def lookup_account(code: str) -> str:
    """Consulta uma conta exclusivamente no plano didático."""
    try:
        return CHART_OF_ACCOUNTS[code]
    except KeyError:
        raise AccountingToolError("Conta inexistente no plano didático.") from None


def prepare_entry(
    proposal: EntryProposal,
    objective: str,
    facts: OperationFacts | None,
    consulted_codes: set[str],
) -> SimulatedEntry:
    """Compara a proposta com fatos confirmados e consultas concluídas."""
    if facts is None:
        raise AccountingToolError("Faltam fatos confirmados para propor um lançamento.")
    proposed_facts = OperationFacts(proposal.debit_code, proposal.credit_code, proposal.amount)
    if proposed_facts != facts:
        raise AccountingToolError("Contas ou valor divergem dos fatos da operação.")
    if not {facts.debit_code, facts.credit_code} <= consulted_codes:
        raise AccountingToolError("Consulte as duas contas antes de propor o lançamento.")
    if proposal.evidence not in objective:
        raise AccountingToolError("O trecho citado não consta no objetivo original.")
    return SimulatedEntry(facts, proposal.evidence)


def register_entry(proposal: SimulatedEntry, existing: SimulatedEntry | None) -> SimulatedEntry:
    """Devolve o registro fictício para armazenamento apenas no estado da execução."""
    if existing is not None:
        raise AccountingToolError("A operação já possui lançamento registrado.")
    return proposal


def confirm_completion(entry: SimulatedEntry | None) -> None:
    """Exige um resultado confirmado para finalizar com sucesso."""
    if entry is None:
        raise AccountingToolError("Finalize apenas depois de registrar o lançamento fictício.")
