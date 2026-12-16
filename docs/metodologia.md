# Metodologia de engenharia

O AccountingAgent trabalha em incrementos orientados por Gates. O [AGENTS.md](../AGENTS.md) centraliza governança, permissões e responsabilidades. A abordagem aplica princípios de *Spec-Driven Development* ao definir objetivo, escopo, requisitos e critérios de aceitação antes de implementar. É uma prática do projeto, sem certificação formal ou adoção do GitHub Spec Kit nesta etapa.

## Do requisito à decisão humana

1. Delimitar o problema, o cenário de uso e as fronteiras do sistema. Distinguir requisitos do curso, decisões da responsável e melhorias opcionais.
2. Inspecionar o estado atual, propor uma solução, registrar riscos e alternativas e obter aprovação do plano.
3. Implementar o incremento aprovado. Separar entradas, decisões do modelo, regras determinísticas, efeitos permitidos e pontos de intervenção humana.
4. Verificar requisitos com inspeções e testes. Testes unitários verificam funções e regras isoladas. Testes de integração exercitam a composição dos módulos. Regressões preservam comportamentos anteriores, como os sete testes da Aula 1.
5. Validar o resultado no cenário educacional definido. Uma execução offline verifica o fluxo simulado. Uma execução real autorizada avalia a integração nas condições registradas.
6. Revisar o diff, apresentar resultados e limitações e obter aprovação humana. Staging, commit, tag e publicação exigem as autorizações correspondentes.

A supervisão humana opera também dentro da aplicação. O loop pode pausar e aguardar uma decisão vinculada à proposta específica. A aprovação de um lançamento fictício e o encerramento de um Gate são decisões com responsabilidades distintas.

## Rastreabilidade

A matriz completa é planejada. Os vínculos já podem ser recuperados pelos Gates, pelo código e pelos testes. Este exemplo mostra a granularidade proposta.

| Requisito | Gate | Implementação | Teste | Evidência e versão |
| --- | --- | --- | --- | --- |
| Vincular aprovação à proposta pendente | [G02](gates/G02.md) | [`AgentLoop.resolve_approval`](../src/accounting_agent/agents/loop.py#L183) | [`test_approval_belongs_to_exact_proposal`](../tests/test_agent_loop.py#L199) | G02.2 e v0.2.0 |
| Bloquear uma chamada quando a projeção excede a margem | [G02](gates/G02.md) | [Preparação e orçamento](../src/accounting_agent/agents/loop.py#L137) | [Bloqueio preventivo](../tests/test_budget.py#L112) | G02.3 e v0.2.0 |

ADRs planejados documentarão contexto, alternativas, decisão, consequências e vínculo com o Gate. Temas iniciais incluem ambiente reproduzível, integração offline e aprovação por proposta. O Markmap está planejado para visualizar sínteses autorais em Markdown no diretório futuro `docs/mapas-mentais/`. [Roadmap](roadmap.md)
