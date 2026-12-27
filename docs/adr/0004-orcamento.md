# ADR 0004 — Controlar orçamento antes e depois da chamada

**Estado** Adotado, registro retrospectivo.

**Evidência do Gate** [G02](../gates/G02.md).

## Contexto e problema

O custo previsto e o uso retornado pelo provedor podem divergir.

## Opções consideradas

Controlar apenas por número de chamadas ou combinar estimativa e uso observado.

## Decisão e consequências

Usar orçamento preventivo e contabilizar o uso antes do despacho. Consumo desconhecido interrompe novas ações. Tarifas didáticas expressam estimativa.

## Verificação

[Código-fonte](../../src/accounting_agent/llm/budget.py) · [Testes](../../tests/test_budget.py)
