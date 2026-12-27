"""Contratos e validações determinísticas do planejamento do Ciclo 1."""

from decimal import Decimal
import re
from typing import Literal

from pydantic import ConfigDict, Field

from accounting_agent.schemas import Money, NonEmptyText, StrictModel, parse_money

PlanAction = Literal["consultar_plano_de_contas", "registrar_lancamento", "finalizar"]
PLAN_ORDER = ("consultar_plano_de_contas", "registrar_lancamento", "finalizar")

# O exercício usa uma única quantia em reais, com centavos e pontuação brasileira.
_BRL = re.compile(r"(?P<sign>[-−+]?)\s*R\$\s*(?P<number>(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),[0-9]{2})(?![0-9]|[.,][0-9])")
_CURRENCY = re.compile(r"R\$")


class PlanStep(StrictModel):
    """Uma ferramenta e o objetivo declarado para sua etapa."""

    model_config = ConfigDict(frozen=True)
    tool: PlanAction
    purpose: NonEmptyText


class ExecutionPlan(StrictModel):
    """Plano imutável, sem códigos contábeis ou decisões de aprovação."""

    model_config = ConfigDict(frozen=True)
    objective: NonEmptyText
    amount: Money
    amount_evidence: NonEmptyText
    steps: tuple[PlanStep, ...] = Field(min_length=3, max_length=3)


class PlannerClarification(StrictModel):
    """Registra uma dúvida material encontrada ao interpretar a operação."""

    question: NonEmptyText


class PlannerDecision(StrictModel):
    """Resposta estruturada integral do Planner."""

    result: ExecutionPlan | PlannerClarification


def validate_plan(plan: ExecutionPlan, operation: str) -> None:
    """Confere a ordem e a única quantia literal antes de habilitar ferramentas."""
    if tuple(step.tool for step in plan.steps) != PLAN_ORDER:
        raise ValueError("Ordem do plano incompatível com o fluxo de lançamento.")
    matches = list(_BRL.finditer(operation))
    if len(matches) != 1 or len(_CURRENCY.findall(operation)) != 1:
        raise ValueError("A operação deve informar uma única quantia em reais.")
    match = matches[0]
    if match["sign"] in {"-", "−"} or plan.amount_evidence != match[0].strip():
        raise ValueError("Evidência monetária incompatível com a operação.")
    amount = parse_money(match["number"].replace(".", "").replace(",", "."))
    if plan.amount != amount:
        raise ValueError("O valor planejado diverge da operação.")


class PlannedCatalogDecision(StrictModel):
    """Solicita o catálogo do Ciclo 1, sem aceitar argumentos."""

    action: Literal["consultar_plano_de_contas"]
    arguments: StrictModel


class PlannedEntryArguments(StrictModel):
    """Duas partidas simples e a base textual da decisão contábil."""

    debit_code: NonEmptyText
    credit_code: NonEmptyText
    debit_amount: Money
    credit_amount: Money
    evidence: NonEmptyText
    justification: NonEmptyText


class PlannedEntryDecision(StrictModel):
    """Propõe o lançamento que ainda depende da aprovação humana."""

    action: Literal["registrar_lancamento"]
    arguments: PlannedEntryArguments
