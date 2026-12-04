"""Experimentos didáticos da Aula 1, com limite explícito de chamadas."""

from accounting_agent.config import load_settings
from accounting_agent.llm.client import invoke_chain

MAX_CALLS = 5
SYSTEM = "Você é um contador."


def run_experiments() -> None:
    """Executa até cinco chamadas sequenciais e imprime respostas e métricas."""
    settings = load_settings()
    calls = 0

    def ask(question: str, **values):
        nonlocal calls
        if calls >= MAX_CALLS:
            raise RuntimeError("Limite de chamadas dos experimentos atingido.")
        calls += 1
        response = invoke_chain(SYSTEM, question, settings, **values)
        print(f"Resposta {calls}: {response.content}")
        usage = getattr(response, "usage_metadata", None)
        print(f"Consumo de tokens: {usage if usage is not None else 'não informado pela API'}")
        return response.content

    print("Experimento 1 — variabilidade")
    question = "Classifique: {descricao}"
    params = {"descricao": "papel e toner, R$ 480"}
    first = ask(question, **params)
    second = ask(question, **params)
    print(f"Respostas iguais: {first == second}")

    print("Experimento 2 — informação externa")
    ask("Qual é o saldo da conta 1.1.2 da empresa fictícia Exemplo Ltda.?")

    print("Experimento 3 — efeito do contexto")
    description = "Recebimento de R$ 1.200 por um serviço prestado."
    question = "Classifique: {descricao}"
    ask(question, descricao=description)
    chart = """1.1.1 — Caixa
1.1.2 — Bancos conta movimento
1.1.3 — Clientes (duplicatas a receber)
2.1.1 — Fornecedores
3.1.1 — Receita de serviços
4.1.1 — Despesa com material de escritório
4.1.2 — Despesa com aluguel"""
    ask("{plano}\n" + question, plano=chart, descricao=description)


if __name__ == "__main__":
    run_experiments()
