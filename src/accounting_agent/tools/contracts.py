"""Contratos das ferramentas da Aula 3, independentes do provedor."""

from pydantic import Field

from accounting_agent.schemas import (
    AccountCode,
    ClarificationArguments,
    EntryProposal,
    FinalizeArguments,
    LookupArguments,
    Money,
    NonEmptyText,
    StrictModel,
)


class ConsultChartArguments(LookupArguments):
    """Consulta a descrição de uma conta do plano didático."""

    account_code: AccountCode = Field(description="Código exato da conta no plano didático.")


class ConsultBalanceArguments(StrictModel):
    """Consulta um saldo fictício fornecido pela aplicação."""

    account_code: AccountCode = Field(description="Código da conta para a qual se solicita um saldo fictício.")


class RegisterEntryArguments(EntryProposal):
    """Propõe um lançamento fictício sujeito às regras do agente."""

    debit_code: AccountCode = Field(description="Código da conta de débito confirmado pela aplicação.")
    credit_code: AccountCode = Field(description="Código da conta de crédito confirmado pela aplicação.")
    amount: Money = Field(description="Valor positivo em texto decimal, com até duas casas, como 12.30.")
    evidence: NonEmptyText = Field(description="Trecho literal da descrição fictícia que sustenta a proposta.")


class ReverseEntryArguments(StrictModel):
    """Propõe estorno integral de um lançamento original em memória."""

    entry_id: NonEmptyText = Field(description="Identificador do lançamento original atribuído pela aplicação.")
    reason: NonEmptyText = Field(description="Justificativa para solicitar o estorno integral do lançamento.")


class AskClarificationArguments(ClarificationArguments):
    """Pede os dados necessários para continuar uma operação fictícia."""

    question: NonEmptyText = Field(description="Pergunta objetiva sobre fatos que faltam na operação.")


class FinishArguments(FinalizeArguments):
    """Solicita o encerramento da execução após o resultado exigido."""
