# Changelog

## v0.4.0 — Publicada

- Planner com saída JSON validada e registro do plano antes da primeira ferramenta. Executor via LangChain e Function Calling no Agent Loop compartilhado.
- Catálogo do Ciclo 1 consultado por ferramenta, partidas validadas em Decimal, aprovação humana individual e finalização explícita.
- 192 testes offline aprovados, com os 173 anteriores preservados. Nas cinco sessões reais, A, B2 e C2 concluíram. B1 e C1 pediram esclarecimento.
- Portal e documentação atualizados com a matriz oficial do Ciclo 1 e as evidências sanitizadas. [G04.6](docs/gates/G04.6.md)

## Alterações posteriores à v0.3.0

- [G03-A](docs/gates/G03-A.md) — Contrato acadêmico `estornar_lancamento`, retentativas tipadas de leitura, oito critérios acadêmicos atendidos e 173 testes offline aprovados.
- [GDOC.1](docs/gates/GDOC.1.md) e [GDOC.2](docs/gates/GDOC.2.md) — Documentação profissional, especificações, ADRs, portal com Markmap e Archify, gráficos experimentais e workflow manual para futura publicação no GitHub Pages.

## v0.3.0 — Publicada

- Function Calling com seis ferramentas autorizadas, Pydantic, JSON Schema e resultados correlacionados em `ToolMessage`.
- Reutilização de Agent Loop, orçamento e aprovação. Proteção contra duplicidade e estorno integral em memória, validado offline e vinculado ao original.
- 157 testes offline aprovados, incluindo 107 preservados. A validação real supervisionada concluiu em quatro chamadas, com 2.691 tokens, custo estimado de USD 0,0003991 e um lançamento fictício de R$ 890,00 após aprovação explícita.
- Carregador real alinhado à v0.2.0 após bloqueio inicial sem chamadas. Simulação padrão e diagnósticos sem exposição de valores.

[Registro do G03](docs/gates/G03.md) · [Evidências e comparação](docs/experimentos.md#aula-3--function-calling)

## GPUB.2a — Documentação profissional

- Apresentação profissional e navegação para a documentação técnica.
- Metodologia por Gates, arquitetura atual, governança contábil, segurança e roadmap.
- Registro dos resultados acadêmicos da Aula 3 e do escopo da v0.2.0.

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
