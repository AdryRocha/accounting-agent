"""Plano de contas fixo e exclusivamente didático da Aula 2."""

from types import MappingProxyType


CYCLE_ONE_CHART = MappingProxyType({
    "1.1.1": "Caixa",
    "1.1.2": "Bancos conta movimento",
    "1.1.3": "Clientes (duplicatas a receber)",
    "2.1.1": "Fornecedores",
    "3.1.1": "Receita de serviços",
    "4.1.1": "Despesa com material de escritório",
    "4.1.2": "Despesa com aluguel",
})

CHART_OF_ACCOUNTS = MappingProxyType({
    "1.1.01": "Bancos",
    "1.1.02": "Caixa",
    "4.1.01": "Material de escritório",
    "4.1.05": "Energia elétrica",
    "4.1.07": "Telefone e internet",
    "4.1.09": "Aluguel",
})


def validate_account_code(code: str) -> str:
    """Exige um código pertencente ao plano de contas da Aula 2."""
    if code not in CHART_OF_ACCOUNTS:
        raise ValueError("Código inexistente no plano de contas didático.")
    return code
