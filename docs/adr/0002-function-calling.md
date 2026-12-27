# ADR 0002 — Vincular Function Calling a um catálogo fechado

**Estado** Adotado, registro retrospectivo.

**Evidência do Gate** [G03](../gates/G03.md).

## Contexto e problema

O modelo precisa propor ações com argumentos e receber observações correlacionadas.

## Opções consideradas

Interpretar ações livres, usar JSON Mode ou vincular ferramentas tipadas.

## Decisão e consequências

Oferecer ferramentas autorizadas no caminho nativo, validar schema e envelope antes do despacho e correlacionar com ToolMessage. A aplicação mantém o caminho JSON para as trajetórias anteriores.

## Verificação

[Código-fonte](../../src/accounting_agent/llm/tool_calling.py) · [Testes](../../tests/test_tool_calling.py)
