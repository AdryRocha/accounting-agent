# ADR 0001 — Usar Decimal para valores monetários

**Estado** Adotado, registro retrospectivo.

**Evidência do Gate** [G02](../gates/G02.md).

## Contexto e problema

Valores fictícios precisam conservar representação decimal e rejeitar entradas fora do contrato.

## Opções consideradas

Float e Decimal.

## Decisão e consequências

Parsear texto decimal com até duas casas e usar Decimal para proposta, lançamento e contrapartida. A API de ferramentas descreve o valor textual e a validação refaz a conversão.

## Verificação

[Código-fonte](../../src/accounting_agent/schemas.py) · [Testes](../../tests/test_tool_contracts.py)
