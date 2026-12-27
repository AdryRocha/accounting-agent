# ADR 0006 — Replicar trajetórias com testes offline

**Estado** Adotado, registro retrospectivo.

**Evidência do Gate** [G03](../gates/G03.md).

## Contexto e problema

A regressão deve ser repetível sem credenciais, rede ou custos do provedor.

## Opções consideradas

Testar com chamadas reais ou injetar respostas simuladas e bloquear dependências externas.

## Decisão e consequências

Usar fixtures, mocks e respostas roteirizadas para verificar validação e efeitos. Evidência offline cobre a aplicação e os contratos exercitados. A validação histórica real tem escopo próprio.

## Verificação

[Código-fonte](../../src/accounting_agent/llm/tool_calling_validation.py) · [Testes](../../tests/test_tool_calling_integration.py)
