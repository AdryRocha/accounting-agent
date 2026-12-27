# G04.1 — Planning & Execution do Ciclo 1

**Baseline** v0.3.0 no commit `78c5a8b`, com 173 testes offline de referência.

O agente recebe o enunciado em linguagem natural e, quando necessária, uma premissa explicitamente confirmada. Planeja antes de agir, consulta o catálogo fornecido no desafio e propõe um único lançamento fictício de duas partidas. Para a operação A, o enunciado permanece integral e a premissa acadêmica de reconhecimento pendente é um campo separado.

| Requisito fornecido | Critério de aceite |
| --- | --- |
| 1. Entrada em linguagem natural | As três operações são aceitas em texto. A sem premissa pede esclarecimento no cenário simulado. |
| 2. Planejamento estruturado e ordenado | JSON validado com objetivo, valor, citação literal e etapas explícitas. Sequência inválida bloqueia a execução. |
| 3. Registro anterior às ferramentas | O histórico contém o plano integral como primeira decisão e o Executor só inicia com registro correspondente. |
| 4. Function Calling, LangChain e Agent Loop | Usar o catálogo do Ciclo 1 por ferramenta, validar a etapa corrente e reutilizar despacho, protocolo e parada. |
| 5. Controles de execução | Planner e Executor compartilham orçamento. Falhas e rejeições preservam a etapa. Aprovação vinculada e consumida uma vez. |
| 6. Partidas dobradas | Duas contas oficiais distintas e consultadas, valores positivos em Decimal, igualdade exata, valor igual ao do plano e evidência literal. |
| 7. Resultado auditável | Relatório inclui lançamento, valor, justificativa, plano, histórico, decisão humana, parada e métricas. |
| 8. Validação real preparada | Roteiro supervisionado, limites e relatório definidos para etapa futura autorizada separadamente. |

A [governança](../../../AGENTS.md) e a [constituição](../../memory/constitution.md) regem as permissões. Esta tabela registra os critérios de implementação offline. A [matriz final](../../../docs/gates/G04.6.md) usa a redação dos oito requisitos oficiais confirmados na revisão e distingue testes offline de execuções reais. As evidências dos G04.2, G04.3 e G04.4 ficam no [registro de implementação](../../../docs/gates/G04.1.md).
