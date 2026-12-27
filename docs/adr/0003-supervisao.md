# ADR 0003 — Vincular aprovação humana à proposta pendente

**Estado** Adotado, registro retrospectivo.

**Evidência do Gate** [G02](../gates/G02.md).

## Contexto e problema

Uma proposta de modelo pode produzir um efeito fictício que precisa de autorização.

## Opções consideradas

Executar imediatamente ou pausar para decisão vinculada à proposta.

## Decisão e consequências

Pausar conforme política e consumir apenas a decisão da solicitação pendente. Estorno sempre exige aprovação. A operação pode parar aguardando intervenção.

## Verificação

[Código-fonte](../../src/accounting_agent/agents/loop.py) · [Testes](../../tests/test_tool_calling_integration.py)
