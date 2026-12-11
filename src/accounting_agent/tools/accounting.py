"""Ferramentas determinísticas para um lançamento exclusivamente fictício."""

from dataclasses import dataclass
from decimal import Decimal

from accounting_agent.chart_of_accounts import CHART_OF_ACCOUNTS, validate_account_code
from accounting_agent.schemas import EntryProposal, parse_money


class AccountingToolError(ValueError):
    """Falha recuperável de uma ferramenta didática."""


@dataclass(frozen=True)
class OperationFacts:
    """Dados estruturados confirmados na origem, fora da decisão do modelo."""

    debit_code: str
    credit_code: str
    amount: Decimal

    def __post_init__(self) -> None:
        validate_account_code(self.debit_code)
        validate_account_code(self.credit_code)
        if self.debit_code == self.credit_code:
            raise ValueError("As contas de débito e crédito devem ser distintas.")
        object.__setattr__(self, "amount", parse_money(self.amount))


@dataclass(frozen=True)
class SimulatedEntry:
    """Dados imutáveis da proposta ou do lançamento fictício."""

    facts: OperationFacts
    evidence: str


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
