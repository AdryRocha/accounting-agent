"""Contratos de classificação e decisão para operações fictícias."""

import re
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from accounting_agent.chart_of_accounts import validate_account_code

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
AccountCode = Annotated[str, AfterValidator(validate_account_code)]


def parse_money(value: object) -> Decimal:
    """Interpreta um valor exato, positivo e com até duas casas decimais."""
    # JSON usa texto decimal para que a conversão não passe por float.
    if isinstance(value, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", value):
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
        raise ValueError("Informe um valor monetário positivo em texto decimal ou Decimal.")
    if value.as_tuple().exponent < -2:
        raise ValueError("O valor deve ter até duas casas decimais.")
    return value


Money = Annotated[Decimal, BeforeValidator(parse_money, json_schema_input_type=str)]


class StrictModel(BaseModel):
    """Base dos contratos que rejeita campos fora do esquema."""

    model_config = ConfigDict(extra="forbid", strict=True)


class Classified(StrictModel):
    """Classificação proposta, acompanhada do fato que a sustenta."""

    status: Literal["classified"]
    account_code: AccountCode
    evidence: NonEmptyText


class NeedsClarification(StrictModel):
    """Pedido de esclarecimento sem conta ou valor presumido."""

    status: Literal["needs_clarification"]
    question: NonEmptyText


class Classification(StrictModel):
    """Resposta discriminada de classificação."""

    result: Annotated[Classified | NeedsClarification, Field(discriminator="status")]


class LookupArguments(StrictModel):
    """Consulta de um código do plano didático."""

    account_code: AccountCode


class EntryProposal(StrictModel):
    """Proposta de lançamento simples, com o mesmo valor nos dois lados."""

    debit_code: AccountCode
    credit_code: AccountCode
    amount: Money
    evidence: NonEmptyText

    @model_validator(mode="after")
    def require_distinct_accounts(self) -> "EntryProposal":
        """Rejeita propostas com débito e crédito na mesma conta."""
        if self.debit_code == self.credit_code:
            raise ValueError("Débito e crédito devem usar contas distintas.")
        return self


class ClarificationArguments(StrictModel):
    """Pergunta necessária para resolver uma informação faltante."""

    question: NonEmptyText


class FinalizeArguments(StrictModel):
    """Encerramento sem argumentos que concedam autorização."""


class LookupDecision(StrictModel):
    """Decisão de consultar o plano de contas."""

    action: Literal["lookup_account"]
    arguments: LookupArguments


class ProposalDecision(StrictModel):
    """Decisão de propor um lançamento para avaliação posterior."""

    action: Literal["propose_entry"]
    arguments: EntryProposal


class ClarifyDecision(StrictModel):
    """Decisão de pedir dados complementares."""

    action: Literal["request_clarification"]
    arguments: ClarificationArguments


class FinalizeDecision(StrictModel):
    """Pedido de encerramento sujeito às regras futuras do Agent Loop."""

    action: Literal["finalize"]
    arguments: FinalizeArguments


class AgentDecision(StrictModel):
    """Decisão tipada dentro da lista fechada de ações da Aula 2."""

    decision: Annotated[
        LookupDecision | ProposalDecision | ClarifyDecision | FinalizeDecision,
        Field(discriminator="action"),
    ]
