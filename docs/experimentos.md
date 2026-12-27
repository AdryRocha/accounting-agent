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

# Aula 2 — Evidências acadêmicas e locais

## Resultados informados pela responsável

O questionário da Aula 2 recebeu 100/100. O experimento complementar do Colab 01 comparou delimitadores Markdown e XML em 24 chamadas.

| Delimitador | Respostas estruturalmente válidas | Tokens de entrada | Tokens de saída | Total |
|---|---:|---:|---:|---:|
| Markdown | 9/12 | 2.133 | 252 | 2.385 |
| XML | 10/12 | 2.181 | 258 | 2.439 |
| **Total** | **19/24** | **4.314** | **510** | **4.824** |

Classificações sem fundamento suficiente passaram pelas validações estrutural e referencial. Uma diferença de um caso válido nessa amostra é insuficiente para afirmar superioridade geral de um formato.

- **Colab 02.** Seis cenários offline aprovados e recuperação de erro em execução real.
- **Colab 03.** Três TODOs implementados, seis cenários aprovados e execução real concluída.
- **Desafio extra.** Oito verificações aprovadas, incluindo seis cenários de regressão.

## Testes do repositório no Dev Container

| Gate | Testes aprovados |
|---|---:|
| G01 | 7 |
| G02.1 | 38 |
| G02.2 | 66 |
| G02.3 | 93 |

A auditoria G02.4.1 reexecutou a suíte de 93 testes com respostas simuladas. O G02.4.2 acrescentou 14 testes offline, totalizando 107, reexecutados no G02.4.3a. A correspondência integral com os enunciados originais permanece pendente. [Notas de estudo da Aula 2](curso/aula-02-notas-de-estudo.md) · [Plano de validação e registro do G02](gates/G02.md)

## Validação integrada do AccountingAgent — execução real aprovada

O módulo foi executado uma única vez com:

~~~bash
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation --execute-real
~~~

Configuração: gpt-6-luna, até seis chamadas e seis iterações, máximo de 300 tokens de saída por chamada, timeout de 30 segundos, zero retentativas automáticas, modo didático e orçamento estimado de USD 0,01. A aplicação forneceu explicitamente os fatos da conta de luz fictícia, sem extração autônoma pelo modelo.

| Chamada | Entrada estimada | Entrada observada | Saída observada | Projeção preventiva (USD) | Custo estimado (USD) | Ação |
|---|---:|---:|---:|---:|---:|---|
| 1 | 5.048 | 1.253 | 70 | 0,0006548 | 0,0001603 | Consultou Energia elétrica |
| 2 | 5.283 | 1.318 | 54 | 0,0006783 | 0,0001588 | Consultou Bancos |
| 3 | 5.500 | 1.383 | 91 | 0,0007000 | 0,0001838 | Propôs e registrou o lançamento |
| 4 | 6.075 | 1.580 | 43 | 0,0007575 | 0,0001795 | Confirmou e finalizou |
| **Total** | **21.906** | **5.534** | **258** | **0,0027906** | **0,0006824** | **Quatro chamadas e quatro iterações** |

O processo terminou com código 0, status `encerrado` e motivo `concluido`. Foram observados 5.792 tokens, sem erros ou consumo desconhecido. Foi confirmado um único registro fictício em memória, com débito em 4.1.05 — Energia elétrica, crédito em 1.1.01 — Bancos e valor `Decimal("890.00")`.

As tarifas didáticas são USD 0,10 por milhão de tokens de entrada e USD 0,50 por milhão de saída. O saldo estimado foi USD 0,0093176, com uso estimado de 6,824% do orçamento. A cobrança efetiva permanece sem conferência.

A execução offline padrão produziu a mesma sequência e o mesmo lançamento em quatro chamadas, com 820 tokens sintéticos e custo estimado de USD 0,000122. A projeção preventiva offline de USD 0,0027807 usou o histórico simulado. Na execução real, a entrada observada aumentou de 1.253 a 1.580 tokens conforme o contexto cresceu. A heurística superestimou a entrada nas quatro chamadas, com fator agregado de aproximadamente 3,96. A projeção preventiva também reservou até 300 tokens de saída por chamada, o que ajuda a explicar sua diferença em relação ao custo estimado pelos tokens observados.

Uma execução de um único cenário é insuficiente para recalibrar a heurística. Ela também não estabelece um teto financeiro absoluto. A compatibilidade remota e a adequação do limite de 300 tokens foram demonstradas apenas para o cenário e a configuração registrados.

Reprodução offline:

~~~bash
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation
~~~

# Aula 3 — Function Calling

A execução real supervisionada reutilizou a conta de energia fictícia de R$ 890,00. A aplicação confirmou débito em 4.1.05 — Energia elétrica e crédito em 1.1.01 — Bancos. A responsável aprovou a proposta antes do registro em memória. O processo encerrou com código 0 e motivo `concluido`, sem estorno.

| Chamada | Ferramenta | Entrada projetada | Entrada observada | Saída observada | Projeção (USD) | Custo estimado (USD) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `consultar_plano_de_contas` | 2.915 | 491 | 77 | 0,0004415 | 0,0000876 |
| 2 | `consultar_plano_de_contas` | 3.469 | 549 | 28 | 0,0004969 | 0,0000689 |
| 3 | `registrar_lancamento` | 4.012 | 607 | 206 | 0,0005512 | 0,0001637 |
| 4 | `finalizar` | 4.704 | 719 | 14 | 0,0006204 | 0,0000789 |
| **Total** | | **15.100** | **2.366** | **325** | **0,0021100** | **0,0003991** |

Houve quatro iterações e 2.691 tokens observados. O custo estimado equivaleu a 3,991% do orçamento de USD 0,01. As projeções reservaram 300 tokens de saída por chamada. A referência didática foi de USD 0,10 por milhão de tokens de entrada e USD 0,50 por milhão de saída. O faturamento efetivo não foi conferido.

| Métrica | v0.2.0 · JSON Mode | v0.3.0 · Function Calling |
| --- | ---: | ---: |
| Chamadas | 4 | 4 |
| Tokens de entrada | 5.534 | 2.366 |
| Tokens de saída | 258 | 325 |
| Tokens totais | 5.792 | 2.691 |
| Custo estimado (USD) | 0,0006824 | 0,0003991 |

Na execução observada, Function Calling usou 53,5% menos tokens totais e apresentou custo estimado 41,5% menor, com aumento de 67 tokens de saída. As duas execuções usaram o mesmo cenário fictício e modelo. Os prompts, o protocolo, a serialização do contexto e a aprovação explícita no G03 diferiram. Uma execução por caminho não permite atribuir causalidade ao protocolo. Os resultados do notebook são evidências acadêmicas com condições próprias.

O [G03](gates/G03.md#configuração-e-validação-real) registra a falha inicial sem envio nem custo, a correção do carregador e a verificação independente do bloqueio preventivo por orçamento.

## Ciclo 1 — Planning & Execution

Cinco sessões independentes exercitaram o Planner e, quando houve plano válido, o Executor via LangChain e Function Calling. A recebeu a premissa acadêmica de reconhecimento pendente. B1 e C1 preservaram os enunciados sem premissa adicional e pararam para esclarecimento. B2 e C2 receberam as respostas humanas em campo separado e retomaram o mesmo fluxo em sessões novas.

| Sessão | Resultado observado | Chamadas / iterações | Tokens de entrada | Tokens de saída | Custo estimado (USD) |
| --- | --- | ---: | ---: | ---: | ---: |
| A | Aluguel fictício registrado após aprovação. `concluido`. | 4 / 4 | 2.396 | 540 | 0,0005096 |
| B1 | Pergunta sobre reconhecimento prévio da compra. `informacoes_insuficientes`. | 1 / 1 | 598 | 173 | 0,0001463 |
| C1 | Pergunta sobre reconhecimento prévio do direito a receber. `informacoes_insuficientes`. | 1 / 1 | 607 | 80 | 0,0001007 |
| B2 | Compra fictícia de R$ 480,00 registrada após aprovação. `concluido`. | 4 / 4 | 2.320 | 515 | 0,0004895 |
| C2 | Liquidação fictícia de R$ 1.200,00 registrada após aprovação. `concluido`. | 4 / 4 | 2.399 | 461 | 0,0004704 |
| **Total** | **Três lançamentos em memória, dois esclarecimentos e zero falhas técnicas.** | **14 / 14** | **8.320** | **1.769** | **0,0017165** |

Os 10.089 tokens descrevem as cinco trajetórias observadas. B1 e C1 consumiram apenas a chamada de planejamento. B2 e C2 incluíram consulta ao catálogo oficial, proposta validada, aprovação humana individual e finalização explícita. Os custos usam as tarifas didáticas, e o total soma orçamentos de sessões independentes.

[Evidência original A](gates/G04.5.md) · [Evidências originais B1 e C1](gates/G04.5-comparativo.md) · [Evidências B2 e C2](gates/G04.5-B2-C2.md) · [Matriz final dos oito requisitos](gates/G04.6.md)
