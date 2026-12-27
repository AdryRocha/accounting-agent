"""Catálogo fechado de ferramentas e conversão para ações da aplicação."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from accounting_agent.planning import PlannedCatalogDecision, PlannedEntryDecision

from accounting_agent.schemas import (
    ClarifyDecision, FinalizeDecision, LookupDecision, ProposalDecision, StrictModel,
)
from accounting_agent.tools.contracts import (
    AcademicReversalArguments, AskClarificationArguments, ConsultBalanceArguments, ConsultChartArguments,
    FinishArguments, RegisterEntryArguments, ReverseEntryArguments,
)


class BalanceDecision(StrictModel):
    """Solicita a leitura de um saldo fornecido pela aplicação."""

    action: Literal["consultar_saldo"] = "consultar_saldo"
    arguments: ConsultBalanceArguments


class ReversalDecision(StrictModel):
    """Solicita validação e aprovação de um estorno integral."""

    action: Literal["estorno"] = "estorno"
    arguments: ReverseEntryArguments


class AcademicReversalDecision(StrictModel):
    """Mantém os argumentos públicos até a resolução da referência no laço."""

    action: Literal["estornar_lancamento"] = "estornar_lancamento"
    arguments: AcademicReversalArguments


ToolDecision = (
    LookupDecision | ProposalDecision | ClarifyDecision | FinalizeDecision
    | BalanceDecision | ReversalDecision | AcademicReversalDecision
    | PlannedCatalogDecision | PlannedEntryDecision
)


@dataclass(frozen=True)
class ToolSpec:
    """Associa nome público, argumentos e ação interna sem despacho dinâmico."""

    name: str
    description: str
    arguments: type[StrictModel]
    decision: type[ToolDecision]
    action: str
    kind: Literal["read", "write", "control"]

    def definition(self) -> dict:
        """Produz a definição usada para vincular a ferramenta ao modelo."""
        # O formato sem o envelope permite que bind_tools aplique strict
        # durante a conversão, inclusive na versão travada do LangChain.
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.arguments.model_json_schema(mode="validation"),
        }

    def validate(self, arguments: Mapping[str, object]) -> ToolDecision:
        """Valida os argumentos antes de construir a ação interna."""
        checked = self.arguments.model_validate(arguments)
        return self.decision.model_validate({"action": self.action, "arguments": checked.model_dump()})


TOOLS: Mapping[str, ToolSpec] = MappingProxyType({
    spec.name: spec for spec in (
        ToolSpec("consultar_plano_de_contas", "Consulta uma conta no plano didático.", ConsultChartArguments,
                 LookupDecision, "lookup_account", "read"),
        ToolSpec("consultar_saldo", "Consulta apenas saldo fictício informado pela aplicação.",
                 ConsultBalanceArguments, BalanceDecision, "consultar_saldo", "read"),
        ToolSpec("registrar_lancamento", "Propõe lançamento fictício sujeito à política de aprovação.",
                 RegisterEntryArguments, ProposalDecision, "propose_entry", "write"),
        ToolSpec("estornar_lancamento", "Solicita estorno integral de um original e exige aprovação humana.",
                 AcademicReversalArguments, AcademicReversalDecision, "estornar_lancamento", "write"),
        ToolSpec("pedir_esclarecimento", "Solicita a informação necessária para continuar.",
                 AskClarificationArguments, ClarifyDecision, "request_clarification", "control"),
        ToolSpec("finalizar", "Solicita o encerramento após o resultado requerido.",
                 FinishArguments, FinalizeDecision, "finalize", "control"),
    )
})
