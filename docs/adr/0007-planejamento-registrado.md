# ADR 0007 — Registrar o plano antes do despacho operacional

**Estado** Aprovado no Ciclo 1 e exercitado nas cinco sessões reais de G04.5.

## Contexto e problema

O fluxo anterior deixava o modelo escolher a próxima ação em cada iteração. O desafio exige um plano observável antes da primeira ferramenta e correspondência entre as etapas e os efeitos.

## Opções consideradas

- Intercalar planejamento e ferramentas numa mesma resposta, com mais validações para separar propostas de efeitos.
- Usar uma fase Planner separada e retomar o protocolo nativo na fase Executor.

## Decisão e consequências

O Planner devolve JSON tipado. O Agent Loop aplica o mesmo orçamento da execução, valida a ordem e a quantia e registra uma cópia do plano no histórico. O Executor gera uma chamada nativa por etapa e só conclui a etapa de escrita após aprovação humana e registro confirmado. O plano de contas fica atrás da ferramenta de consulta. O passo adicional tem custo de modelo e permanece na mesma contagem de iterações. Um plano inválido encerra a execução antes das ferramentas.

O cenário comporta um lançamento em memória, com duas partidas. A conferência do sentido contábil da proposta é parte da revisão humana.

## Verificação

[Implementação](../../src/accounting_agent/agents/planning_loop.py) · [Testes offline](../../tests/test_planning_execution.py) · [Matriz final](../gates/G04.6.md) · [Experimentos reais](../experimentos.md#ciclo-1--planning--execution)
