# Changelog

## Em revisão — GPUB.2a

- Apresentação profissional e navegação para a documentação técnica.
- Metodologia por Gates, arquitetura atual, governança contábil, segurança e roadmap.
- Registro dos resultados acadêmicos da Aula 3 e do escopo da v0.2.0. A implementação da v0.3.0 permanece planejada.

## v0.2.0 — Publicada anteriormente

- Integração da Aula 2 com prompts Markdown zero-shot e few-shot, modo JSON, schemas Pydantic, plano de contas didático e valores em Decimal.
- Agent Loop com estado e histórico, ações permitidas, ferramentas simuladas, tratamento de ambiguidades, recuperação de falhas e motivos explícitos de parada.
- Aprovação humana vinculada à proposta exata, bloqueio de registros duplicados e separação entre decisões do modelo e validações determinísticas.
- Orçamento estimado antes da chamada, contabilização após a resposta, interrupção por limite ou consumo desconhecido e telemetria sanitizada no módulo executável.
- Suíte ampliada de sete testes na v0.1.0 para 107 testes offline. Uma execução real autorizada concluiu em quatro chamadas, com 5.792 tokens observados e um lançamento fictício de R$ 890,00. Custo estimado de USD 0,0006824 pelas tarifas didáticas. A cobrança efetiva permanece sem conferência.
- Registro exclusivamente em memória. Validação real restrita a um cenário, sem comprovação de eficácia contábil em produção. A estimativa preventiva não garante o teto financeiro.

Reprodução offline:

~~~bash
.venv/bin/python -I -B -m pytest -p no:cacheprovider -q
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation
~~~

Execução real, mediante autorização explícita e configuração compatível:

~~~bash
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation --execute-real
~~~

[Registro do G02](docs/gates/G02.md) · [Evidências experimentais](docs/experimentos.md)

## v0.1.0 — Publicada

- Base Python, LangChain e UV, com Dev Container, licença MIT e configuração local por variáveis de ambiente.
- Três experimentos da Aula 1 sobre variabilidade, informação indisponível e efeito do contexto.
- Sete testes unitários offline e cinco chamadas reais registradas na execução manual da Aula 1.

[Registro do G01](docs/gates/G01.md)
