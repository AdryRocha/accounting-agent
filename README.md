# AccountingAgent

O AccountingAgent (MeuAssistenteContábil) é o projeto integrador do curso **Engenharia de Agentes em Produção** do I2A2 Brasil. Usa Python e LangChain para estudar como um modelo propõe ações e como uma aplicação valida, executa e audita decisões em operações contábeis fictícias.

A versão publicada é **v0.1.0**, com os experimentos da Aula 1. A **v0.2.0 está em preparação**, com a integração da Aula 2 validada offline e em uma execução real autorizada do cenário fictício.

## Funcionalidades

- **Aula 1.** Três experimentos para observar variabilidade, reação à falta de dados e efeito do plano de contas no contexto.
- **Aula 2.** Prompts Markdown zero-shot e few-shot, saídas JSON validadas com Pydantic, plano de contas didático, valores com Decimal, Agent Loop, supervisão humana e orçamento estimado.
- **Registro fictício.** A aplicação fornece os fatos estruturados. O agente consulta as contas, propõe um lançamento e opera exclusivamente em memória.

## Arquitetura

```mermaid
flowchart TD
    A["Descrição fictícia e fatos estruturados"] --> L["Agent Loop e estado"]
    L --> P["Preparação do prompt e estimativa"]
    P --> B{"Há margem no orçamento?"}
    B -- Sim --> M["Adaptador do modelo"]
    B -- Não --> E["Parada com motivo registrado"]
    M --> C["Contabilização de uso"]
    C -- "Orçamento atingido ou consumo desconhecido" --> E
    C --> V["Validação Pydantic e regras da aplicação"]
    V --> T["Ações validadas e ferramentas em memória"]
    T -- "Proposta sujeita a aprovação" --> H["Pausa para aprovação humana"]
    H -- "Proposta aprovada e registrada" --> L
    T -- "Observação e estado atualizado" --> L
    T -- "Resultado confirmado" --> E
```

O diagrama mostra o caminho com orçamento. Os testes também podem injetar um decisor simples para exercitar o loop isoladamente.

| Diretório | Conteúdo |
|---|---|
| `src/accounting_agent/llm/` | Cliente da Aula 1, prompts, adaptação JSON e orçamento |
| `src/accounting_agent/agents/` | Estado, histórico, políticas e Agent Loop |
| `src/accounting_agent/tools/` | Consultas e registros fictícios |
| `tests/` | Testes offline das duas aulas |
| `docs/` | Experimentos, evidências dos Gates e notas de estudo |

Os schemas e o plano de contas estão na raiz do pacote `accounting_agent`.

## Ambiente e testes

Use Python **3.12 ou superior**, UV e o Dev Container do projeto. No terminal, a partir da raiz do repositório:

```bash
uv sync --locked
.venv/bin/python -I -B -m pytest -p no:cacheprovider -q
```

A instalação pode consultar o índice de pacotes. Com o ambiente preparado, os testes offline usam respostas simuladas e dispensam credenciais. A preparação da v0.2.0 registrou **107 testes aprovados**. Para reproduzir a validação integrada offline, sem credenciais:

~~~bash
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation
~~~

O modo padrão simula as respostas e as métricas de uso. Para repetir o cenário com a API, é necessária autorização explícita e configuração local compatível:

~~~bash
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation --execute-real
~~~

A execução real aprovada concluiu em quatro chamadas, com um único lançamento fictício de R$ 890,00. O custo estimado pelas tarifas didáticas foi de USD 0,0006824. A cobrança efetiva segue sem conferência. [Evidências da execução](docs/experimentos.md)

## Experimentos da Aula 1

Para a execução manual, configure um arquivo local `.env` a partir de [`.env.example`](.env.example), mantendo `OPENAI_API_KEY` fora do versionamento. O exemplo define `OPENAI_MODEL=gpt-6-luna`, `OPENAI_MAX_TOKENS=300` e `OPENAI_TIMEOUT_SECONDS=30`.

```bash
.venv/bin/python -I -B -m accounting_agent.llm.experiments
```

Uma execução completa faz cinco chamadas reais, sem retentativas automáticas. A validação integrada real da Aula 2 exige autorização própria. [Resultados experimentais](docs/experimentos.md) · [Gate G01](docs/gates/G01.md) · [Gate G02 e plano de validação](docs/gates/G02.md)

## Segurança, governança e custo

A aplicação rejeita ações e argumentos fora do esquema, confere propostas com os fatos fornecidos e registra os motivos de parada. Propostas acima de R$ 10.000,00 pausam no modo didático. No modo supervisionado, cada proposta exige aprovação explícita. Use somente dados fictícios. O projeto tem finalidade didática. A validação contábil profissional e a escrituração oficial ficam fora do escopo.

No caminho com orçamento, o valor inicial é **USD 0,01 por execução**. A estimativa preventiva considera o contexto e o limite de saída. Após cada resposta, o sistema compara o custo estimado dos tokens observados com o orçamento. Consumo desconhecido interrompe novas chamadas. As tarifas são referências didáticas e o faturamento real pode diferir da projeção.

No Dev Container, o Bubblewrap pode falhar ao criar namespaces. Execuções necessárias fora do sandbox exigem aprovação manual pontual. [Diagnóstico do G00.3](docs/gates/G00.3.md)

## Progresso

| Versão | Situação |
|---|---|
| v0.1.0 | Publicada. Experimentos da Aula 1. |
| v0.2.0 | Em preparação. Integração da Aula 2 com 107 testes offline e validação real aprovada para um cenário. |

A release v0.2.0 aguarda revisão do conjunto candidato, autorização de staging e as aprovações de versionamento e publicação. [Histórico de versões](CHANGELOG.md) [Notas de estudo da Aula 2](docs/curso/aula-02-notas-de-estudo.md)
