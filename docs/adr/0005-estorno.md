# ADR 0005 — Registrar estorno por contrapartida

**Estado** Adotado, registro retrospectivo.

**Evidência do Gate** [G03](../gates/G03.md).

## Contexto e problema

O original deve continuar rastreável depois da correção fictícia.

## Opções consideradas

Excluir o original, editar seu conteúdo ou acrescentar contrapartida integral.

## Decisão e consequências

Inverter contas e preservar valor e vínculo com o original. Uma aprovação humana autoriza a contrapartida em memória. No G03-A a referência pública 1 atende ao cenário de um original por execução.

## Verificação

[Código-fonte](../../src/accounting_agent/tools/accounting.py) · [Testes](../../tests/test_tool_calling_integration.py)
