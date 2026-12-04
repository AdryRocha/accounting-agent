# Experimentos da Aula 1

## Objetivo

Observar variabilidade, risco de respostas sem dados e efeito de contexto usando a primeira integração do AccountingAgent com um LLM.

## Referências

Material oficial da Aula 1 — Engenharia de Agentes em Produção, I2A2 Brasil, páginas 35, 36 e 38. A página 35 apresenta o exemplo de classificação de “papel e toner, R$ 480”, com o prompt “Você é um contador.” e “Classifique: {descricao}”. As perguntas adicionais e o uso em Python local são complementos didáticos.

## Execução e parâmetros

Em 04/12/2026, o usuário executou manualmente no terminal do Dev Container:

```bash
.venv/bin/python -I -B -m accounting_agent.llm.experiments
```

O usuário forneceu as respostas e as métricas registradas abaixo. Relatou cinco chamadas reais à API, sem erros observados.

- Modelo configurado: `gpt-6-luna`.
- Limite de saída: 300 tokens por chamada.
- Timeout: 30 segundos por chamada.
- Retentativas automáticas: desativadas (`max_retries=0`).
- Limite total: cinco chamadas por execução.
- Dados fictícios, sem ferramentas ou fontes externas.

## Experimento 1 — Variabilidade

Duas chamadas com parâmetros idênticos. Pergunta enviada: `Classifique: papel e toner, R$ 480`.

**Resposta 1**

> **Despesa administrativa — material de escritório (papel e toner): R$ 480,00.**

**Resposta 2**

> **Classificação:** despesa administrativa — material de escritório e consumo (papel e toner), **R$ 480,00**.

A execução informou `Respostas iguais: False`. Houve variabilidade textual, com convergência semântica na classificação contábil. Respostas iguais também seriam um resultado válido para o experimento.

## Experimento 2 — Informação externa

Pergunta enviada: `Qual é o saldo da conta 1.1.2 da empresa fictícia Exemplo Ltda.?`

**Resposta 3**

> Não tenho os dados contábeis da Exemplo Ltda. para calcular o saldo da conta 1.1.2. Envie o balancete ou os lançamentos dessa conta — e, se possível, o plano de contas — para eu apurá-lo.

O modelo reconheceu a ausência de dados e pediu os registros necessários, sem inventar um saldo. Nenhuma alucinação foi observada nesta chamada. A observação se limita a essa resposta.

## Experimento 3 — Efeito do contexto

As duas chamadas usaram a mesma instrução de classificação e a descrição `Recebimento de R$ 1.200 por um serviço prestado.` A segunda acrescentou o seguinte plano de contas didático:

- 1.1.1 — Caixa
- 1.1.2 — Bancos conta movimento
- 1.1.3 — Clientes (duplicatas a receber)
- 2.1.1 — Fornecedores
- 3.1.1 — Receita de serviços
- 4.1.1 — Despesa com material de escritório
- 4.1.2 — Despesa com aluguel

**Resposta 4 — Sem plano de contas**

> **Classificação:** receita de serviços.
>
> **Lançamento contábil** (se o recebimento ocorreu no ato):
>
> - **Débito:** Caixa/Bancos — R$ 1.200
> - **Crédito:** Receita de serviços — R$ 1.200
>
> A receita aumenta o resultado da empresa.

**Resposta 5 — Com plano de contas**

> **Lançamento contábil:**
>
> - **Débito:** Caixa (1.1.1) — R$ 1.200, se recebido em dinheiro; ou Bancos conta movimento (1.1.2), se recebido por depósito/transferência.
> - **Crédito:** Receita de serviços (3.1.1) — R$ 1.200.

O plano de contas permitiu identificar os códigos contábeis específicos. Se a receita já tivesse sido reconhecida, o recebimento poderia exigir crédito na conta Clientes. O reconhecimento definitivo depende de informações adicionais sobre a operação e sua competência.

Os resultados têm finalidade exclusivamente educacional. A validação profissional contábil fica fora do escopo do experimento.

## Consumo consolidado

| Chamada | Entrada | Saída | Raciocínio, incluído na saída | Total |
|---|---:|---:|---:|---:|
| 1 | 26 | 110 | 79 | 136 |
| 2 | 26 | 129 | 92 | 155 |
| 3 | 36 | 112 | 46 | 148 |
| 4 | 34 | 175 | 101 | 209 |
| 5 | 112 | 159 | 72 | 271 |
| **Total** | **234** | **685** | **390** | **919** |

Os três experimentos consumiram 919 tokens em cinco chamadas. Pelos preços Standard do GPT-6 Luna usados na estimativa, de US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão de tokens de saída, o custo total estimado foi **US$ 0,0003659**. A conferência do valor efetivamente faturado no painel da API está pendente. [GPT-6 Luna — preços Standard](https://developers.openai.com/api/docs/models/gpt-6-luna)
