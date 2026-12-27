# Guia didático do código

## Planning & Execution do Ciclo 1

| Módulo | Ponto de leitura |
| --- | --- |
| [planning.py](../src/accounting_agent/planning.py) | `ExecutionPlan` guarda etapas imutáveis. `validate_plan` confere ordem, evidência literal e valor monetário. |
| [llm/planner.py](../src/accounting_agent/llm/planner.py) | `prepare_planner` monta a chamada JSON adiada e mantém a premissa em campo separado. O retorno bruto fica disponível apenas para a validação e a medição da chamada. |
| [agents/planning_loop.py](../src/accounting_agent/agents/planning_loop.py) | `PlanningLoop` registra o plano antes do Executor, controla correspondência de etapa e só avança a etapa de escrita depois da aprovação. `prepare_cycle_entry` confere as partidas. `PlanningState.report` reúne o histórico e o resultado. |
| [chart_of_accounts.py](../src/accounting_agent/chart_of_accounts.py) | `CYCLE_ONE_CHART` define o catálogo oficial do Ciclo 1, acessado pela ferramenta de consulta. |

Para seguir uma operação sem credenciais, acompanhe a fixture A, B ou C em [test_planning_execution.py](../tests/test_planning_execution.py). Compare a pausa e a retomada simuladas com as [cinco sessões reais](experimentos.md#ciclo-1--planning--execution). A seção a seguir documenta o caminho histórico que a regressão também cobre.

## Caminho histórico

A aplicação recebe uma descrição fictícia e, quando disponíveis, fatos estruturados confirmados. O modelo sugere uma ação. O Agent Loop governa a execução e mantém o estado em memória.

| Módulo | Classes, funções e papel no fluxo |
| --- | --- |
| [config.py](../src/accounting_agent/config.py) | `Settings` concentra parâmetros. `load_settings` lê a configuração autorizada e `ConfigurationError` representa falhas de configuração. Os caminhos simulados usam dados explícitos. |
| [chart_of_accounts.py](../src/accounting_agent/chart_of_accounts.py) e [schemas.py](../src/accounting_agent/schemas.py) | `validate_account_code` consulta o plano didático. `parse_money` converte e valida valores positivos em Decimal. `StrictModel` proíbe campos extras. `Classification`, `EntryProposal` e `AgentDecision` descrevem dados e decisões. |
| [client.py](../src/accounting_agent/llm/client.py), [prompts.py](../src/accounting_agent/llm/prompts.py) e [experiments.py](../src/accounting_agent/llm/experiments.py) | `build_chain` associa prompts e cliente. `make_prompt` compõe instruções para o modo estruturado. `run_experiments` usa o provedor nos experimentos da Aula 1. |
| [structured.py](../src/accounting_agent/llm/structured.py) | `classify` e `decide` validam a saída JSON. `prepare_decision` cria uma chamada adiada. `ModelReply` e `StructuredResult` representam a resposta e a validação. |
| [tool_calling.py](../src/accounting_agent/llm/tool_calling.py) | `prepare_tool_decision` vincula o catálogo e prepara uma única chamada. `parse_tool_turn` valida envelope, identificador e argumentos. `ToolTurn` reconstrói o transcript, e `tool_result` associa cada resultado ao identificador da chamada. |
| [budget.py](../src/accounting_agent/llm/budget.py) | `PreparedCall` carrega estimativas e o invocador. `BudgetPolicy` calcula limites e `BudgetUsage` decide a admissão em `permits` e incorpora metadados em `observe`. |
| [state.py](../src/accounting_agent/agents/state.py) e [loop.py](../src/accounting_agent/agents/loop.py) | `AgentState` guarda fatos, propostas, histórico e resultado. `DecisionContext` oferece os dados da iteração. `LoopPolicy` define limites e aprovação. `AgentLoop.run` executa ações e `resolve_approval` consome uma decisão humana vinculada à proposta. |
| [contracts.py](../src/accounting_agent/tools/contracts.py) e [registry.py](../src/accounting_agent/tools/registry.py) | Os contratos Pydantic validam argumentos. `ToolSpec.definition` expõe o schema e `ToolSpec.validate` constrói uma decisão tipada. `TOOLS` delimita o catálogo. |
| [accounting.py](../src/accounting_agent/tools/accounting.py) | `OperationFacts` valida os dados confirmados. `prepare_entry` verifica consistência, `register_entry` impede duplicidade e `prepare_reversal` constrói a contrapartida. `retry_safe_read` é usado nas consultas nativas. |
| [integration_validation.py](../src/accounting_agent/llm/integration_validation.py) e [tool_calling_validation.py](../src/accounting_agent/llm/tool_calling_validation.py) | Entradas de validação dos caminhos JSON e nativo. `run_validation` registra trajetórias JSON e `run_offline` fornece uma trajetória nativa simulada. |

## Leitura guiada do Agent Loop

1. Comece em `AgentLoop.run` e observe `_next_reply`. Ela verifica o orçamento antes da chamada preparada e contabiliza o retorno antes de interpretar a decisão. Essa ordem evita efeitos mesmo quando um retorno que ultrapassa o limite já contém uma ação válida.
2. Compare `parse_tool_turn` com o adaptador estruturado. No caminho nativo, o identificador correlaciona a mensagem de ferramenta. A identidade do lançamento vem da aplicação. Por isso, mudar um identificador do transcript não autoriza novo registro.
3. Leia `_execute` e `resolve_approval` juntos. A primeira função verifica e pode pausar uma proposta. A segunda consome a solicitação correspondente. No estorno, a referência pública `1` resolve o original em memória e a aprovação acrescenta a contrapartida.
4. Observe os motivos de parada em `StopReason`. O laço distingue conclusão explícita, necessidade de esclarecimento, orçamento, erros consecutivos, falta de progresso e iterações esgotadas.

## Exercício offline

Execute `uv run --offline --locked --no-sync python -m accounting_agent.llm.tool_calling_validation` no ambiente já preparado. Compare o relatório simulado com [os testes de integração](../tests/test_tool_calling_integration.py). Siga consulta, aprovação, registro, estorno e finalização. Use [os testes de orçamento](../tests/test_budget.py) para observar o que muda quando o uso é desconhecido.
