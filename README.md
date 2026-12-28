# AccountingAgent

[![AccountingAgent — MeuAssistenteContábil. Engenharia de agentes aplicada à contabilidade fictícia.](docs/assets/identidade/banner.png)](https://adryrocha.github.io/accounting-agent/)

**Engenharia de Agentes de IA aplicada à Contabilidade**

[GitHub](https://github.com/AdryRocha/accounting-agent) · [Arquitetura](docs/arquitetura.md) · [Guia do código](docs/guia-do-codigo.md) · [Estudos](docs/curso/mapa-aulas.md) · [ADRs](docs/adr/README.md) · [Portal](site/README.md) · [Roadmap](docs/roadmap.md)

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-2563EB?labelColor=0B162C)
![LangChain](https://img.shields.io/badge/LangChain-integração-153C65?labelColor=0B162C)
![UV 0.13.12 no Dev Container](https://img.shields.io/badge/UV-0.13.12-2563EB?labelColor=0B162C)
![Licença MIT](https://img.shields.io/badge/licença-MIT-153C65?labelColor=0B162C)

[![192 testes offline](https://img.shields.io/badge/testes_offline-192-2563EB?labelColor=0B162C)](#evidências)
[![8 requisitos acadêmicos](https://img.shields.io/badge/requisitos_acadêmicos-8-2563EB?labelColor=0B162C)](docs/gates/G04.6.md#matriz-final-dos-oito-requisitos-oficiais)
[![3 operações fictícias concluídas em sessões reais supervisionadas](https://img.shields.io/badge/operações_supervisionadas_concluídas-3-153C65?labelColor=0B162C)](docs/experimentos.md#ciclo-1--planning--execution)

O **AccountingAgent (MeuAssistenteContábil)** é um projeto educacional e experimental do curso **Engenharia de Agentes de IA em Produção — I2A2 Brasil**, série IA para Experts. O projeto usa operações contábeis fictícias para estudar como um modelo propõe ações, como a aplicação verifica essas propostas e onde uma decisão humana é necessária.

## Estado do projeto

| Marco | Situação |
| --- | --- |
| **v0.1.0** | Integração inicial com LLM e experimentos da Aula 1. |
| **v0.2.0** | Versão publicada anteriormente e presente na tag local. Integração da Aula 2 com Agent Loop, estado, orçamento e aprovação humana. |
| **v0.3.0** | Baseline publicado conforme o encerramento de GPUB.4. Function Calling integrado, 157 testes offline e uma validação real supervisionada registrada. [Código da tag](https://github.com/AdryRocha/accounting-agent/tree/v0.3.0) |
| **G03-A publicado** | Incremento publicado após a tag v0.3.0, com 173 testes offline e oito critérios atendidos. [Evidências](docs/gates/G03-A.md) |
| **v0.4.0** | Planning & Execution do Ciclo 1. 192 testes offline e três operações fictícias concluídas em validação real supervisionada. [Código da tag](https://github.com/AdryRocha/accounting-agent/tree/v0.4.0) · [G04.6](docs/gates/G04.6.md) |

## Funcionalidades

- Executa experimentos sobre variabilidade do modelo, ausência de informação e efeito do contexto.
- Usa prompts Markdown zero-shot e few-shot e valida decisões JSON com Pydantic.
- Mantém estado e histórico de decisões, consulta um plano de contas didático e trata ambiguidades e falhas recuperáveis.
- Confere contas, valores em `Decimal` e evidências textuais contra a operação fictícia fornecida pela aplicação.
- Pausa para aprovação conforme a política, vincula a decisão humana à proposta pendente e evita duplicar o registro.
- Estima o custo antes de uma chamada, contabiliza o uso observado e interrompe diante de limites ou consumo desconhecido.
- Registra um lançamento fictício em memória e exige confirmação do resultado para concluir com sucesso.

- Oferece seis ferramentas autorizadas em Function Calling e devolve resultados correlacionados com `ToolMessage`.
- Valida estorno integral fictício em memória com aprovação humana explícita e preservação do original. O estorno foi exercitado offline.
- No Ciclo 1, registra um plano estruturado antes de usar ferramentas e compartilha o orçamento entre Planner e Executor. O Executor consulta o plano de contas por ferramenta e exige aprovação humana para registrar partidas fictícias em memória.

O escopo cobre aprendizagem e experimentação. Escrituração oficial, persistência contábil, apuração tributária e uso profissional em produção ficam fora da versão atual.

## Arquitetura

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#DBEAFE","primaryTextColor":"#0B162C","primaryBorderColor":"#2563EB","lineColor":"#2563EB","edgeLabelBackground":"#F8FAFC"}}}%%
flowchart TD
    A["Descrição fictícia e fatos confirmados"] --> B["Agent Loop e estado"]
    B --> C["Prepara decisão e estima custo"]
    C --> D{"Orçamento permite a chamada?"}
    D -->|Modo JSON| E["Adaptador JSON Mode"]
    D -->|Function Calling| N["Adaptador de ferramentas"]
    D -->|Não| X["Encerra com motivo"]
    E --> F["Contabiliza uso observado"]
    N --> F
    F -->|Limite ou consumo desconhecido| X
    F -->|Uso conhecido e margem disponível| G["Valida JSON, ação e argumentos"]
    G --> H["Executa ação autorizada pelas regras"]
    H -->|Consulta ou falha recuperável| B
    H -->|Proposta exige aprovação| I["Pausa para decisão humana"]
    H -->|Proposta liberada pela política| J["Registro fictício em memória"]
    I -->|Aprovação vinculada à proposta| J
    I -->|Rejeição| X
    J --> K["Observação ou ToolMessage correlacionada"]
    K --> B
    H -->|Esclarecimento ou finalização| X
    classDef execution fill:#DBEAFE,stroke:#2563EB,color:#0B162C
    classDef decision fill:#153C65,stroke:#46C5ED,color:#F8FAFC
    class B,C,F,G,H,J,K execution
    class D,I,X decision
```

O diagrama mostra o caminho com orçamento. O loop também aceita um decisor injetado, usado para verificar regras e transições isoladamente. [Arquitetura técnica](docs/arquitetura.md)

### Diagramas interativos

[![Prévia da arquitetura do Ciclo 1 no Archify](docs/assets/identidade/archify-arquitetura.png)](https://adryrocha.github.io/accounting-agent/archify/arquitetura.html)

[![Prévia do Agent Loop no Archify](docs/assets/identidade/archify-agent-loop.png)](https://adryrocha.github.io/accounting-agent/archify/agent-loop.html)

[Arquitetura interativa](https://adryrocha.github.io/accounting-agent/archify/arquitetura.html) · [Agent Loop interativo](https://adryrocha.github.io/accounting-agent/archify/agent-loop.html) · [Arquitetura do Ciclo 1 em Mermaid](docs/arquitetura.md#ciclo-1--planning--execution)

## Tecnologias e estrutura

O pacote requer Python 3.12 ou superior. LangChain e `langchain-openai` integram o modelo, Pydantic valida as saídas, `python-dotenv` carrega a configuração local e pytest executa a suíte offline. UV resolve o ambiente a partir de `uv.lock`. O Dev Container usa Debian Bookworm, Python 3.12 e UV 0.13.12. [Dependências](pyproject.toml) · [Dockerfile](.devcontainer/Dockerfile)

| Caminho | Conteúdo |
| --- | --- |
| [`.devcontainer/`](.devcontainer/) | Dockerfile e configuração do VS Code Dev Containers. |
| [`src/accounting_agent/agents/`](src/accounting_agent/agents/) | Agent Loop, tipos de estado e políticas de execução. |
| [`src/accounting_agent/llm/`](src/accounting_agent/llm/) | Cliente, prompts, adaptação JSON, orçamento, experimentos e validação integrada. |
| [`src/accounting_agent/tools/`](src/accounting_agent/tools/) | Consulta e registro contábil fictício. |
| [`src/accounting_agent/`](src/accounting_agent/) | Configuração, schemas e plano de contas. `skills/` contém o inicializador do pacote. |
| [`tests/`](tests/) | Testes offline das três aulas, incluindo contratos, protocolo e integração. |
| [`docs/`](docs/README.md) | Arquitetura, metodologia, governança, roadmap, Gates e evidências. |

```text
src/accounting_agent/
├── agents/                  # Estado, Agent Loop e Executor do Ciclo 1
│   └── planning_loop.py     # Registra o plano e controla etapas e aprovação
├── llm/                     # Adaptadores, cliente, orçamento e validação
│   ├── planner.py           # Prepara e valida a resposta JSON do Planner
│   └── tool_calling.py      # Valida e correlaciona as chamadas de ferramentas
├── tools/                   # Catálogo, contratos e operações fictícias
├── chart_of_accounts.py     # Planos de contas dos cenários
├── planning.py              # Contratos de planejamento e validação da ordem
├── schemas.py               # Decisões estruturadas e montantes em Decimal
├── config.py                # Configuração da integração
└── skills/                  # Inicializador do pacote
```

[Guia didático do código](docs/guia-do-codigo.md)

## Reprodução com Docker, Dev Container e UV

1. Com Docker em execução, abra o repositório no VS Code com a extensão Dev Containers.
2. Na paleta de comandos, execute **Dev Containers: Reopen in Container**. O ambiente usa o usuário `vscode`. [Configuração do container](.devcontainer/devcontainer.json)
3. No terminal do container, na raiz do projeto, prepare o ambiente com o lockfile.

```bash
uv sync --locked
```

A preparação pode consultar o índice de pacotes. Com o ambiente preparado, execute os testes e a validação integrada offline.

```bash
.venv/bin/python -I -B -m pytest -p no:cacheprovider -q
.venv/bin/python -I -B -m accounting_agent.llm.integration_validation
.venv/bin/python -I -B -m accounting_agent.llm.tool_calling_validation
```

Os comandos offline usam respostas simuladas e dispensam credenciais. Para um experimento real autorizado separadamente, use variáveis de ambiente ou um `.env` local a partir do [modelo de configuração](.env.example). Mantenha a chave de API fora do Git. Os módulos integrados selecionam o modo real com a opção explícita `--execute-real`. O caminho com ferramentas exige terminal interativo para a aprovação.

No cenário offline de Function Calling, o laço consulta contas e saldo e registra a proposta de R$ 12,30 após aprovação simulada. No G03-A, a chamada abaixo solicita o estorno do único original da execução. O laço aguarda nova aprovação antes de acrescentar a contrapartida e exige `finalizar` para concluir.

```json
{"name":"estornar_lancamento","args":{"numero_lancamento":1,"motivo":"Correção fictícia do exercício."}}
```

## Evidências

[![Gráficos de testes offline, tokens observados e custos estimados nos experimentos históricos](docs/assets/identidade/resultados.png)](https://adryrocha.github.io/accounting-agent/#experimentos)

| Origem | Verificação | Execução real registrada |
| --- | --- | --- |
| **v0.1.0 · Aula 1** | 7 testes offline aprovados. | 5 chamadas nos experimentos. |
| **v0.2.0 · Aula 2** | 107 testes offline aprovados. | 4 chamadas na validação integrada, 5.792 tokens observados e custo estimado de USD 0,0006824. |
| **v0.3.0 · publicada** | 157 testes offline aprovados, com 107 preservados e 50 novos. | 4 chamadas, 2.691 tokens observados e custo estimado de USD 0,0003991. |
| **G03-A · publicado** | 173 testes offline aprovados, com 157 preservados e 16 novos. Oito critérios acadêmicos verificados. | Validação offline com respostas simuladas. |
| **v0.4.0 · publicada** | 192 testes offline aprovados, com 173 preservados e 19 novos. | A, B2 e C2 concluíram após aprovação humana. B1 e C1 encerraram com pedidos de esclarecimento. [Cinco sessões](docs/experimentos.md#ciclo-1--planning--execution) |
| **Aula 3 · exercício acadêmico** | 4 notebooks concluídos e 8 testes oficiais aprovados no exercício principal, conforme resultados informados pela responsável. | 4 chamadas, 1.906 tokens observados e custo estimado de USD 0,0002502. |

Os custos usam tarifas didáticas. O faturamento efetivo da validação da v0.2.0 ficou sem conferência. Cada execução tem cenário e configuração próprios, portanto os números descrevem os respectivos experimentos. [G01](docs/gates/G01.md) · [G02](docs/gates/G02.md) · [G03](docs/gates/G03.md) · [Registro experimental](docs/experimentos.md) · [Aula 3 e roadmap](docs/roadmap.md)

## Governança, segurança e desenvolvimento

A aplicação usa fatos fornecidos pela própria simulação. O modelo propõe e as regras determinísticas verificam se a ação pode prosseguir. O modo didático pede aprovação para valores acima de R$ 10.000,00. O modo supervisionado exige aprovação por proposta. O orçamento didático inicial da validação integrada é de USD 0,01 por execução. A estimativa depende do contexto e do limite de saída e pode divergir do faturamento.

A governança contábil prevê verificação de fontes oficiais, competência, jurisdição e vigência antes de aplicar regras brasileiras em trabalhos futuros. O material atual usa dados fictícios e tem finalidade educacional. [Governança contábil](docs/governanca-contabil.md) · [Segurança e relato de problemas](SECURITY.md)

O desenvolvimento segue Gates sob governança do [AGENTS.md](AGENTS.md). Cada incremento vincula escopo, requisitos, implementação, verificações, evidências e aprovação humana. O [roadmap](docs/roadmap.md) distingue marcos do curso e do monorepo. O [índice técnico](docs/README.md) reúne a metodologia, a arquitetura e os registros históricos.

| Prática | Onde acompanhar |
| --- | --- |
| Gates | [Metodologia](docs/metodologia.md), [índice dos Gates](docs/README.md#gates-e-evidências) e [portal](https://adryrocha.github.io/accounting-agent/#gates). |
| Spec Kit | [Fluxo de especificação](docs/sdd.md), [constituição](.specify/memory/constitution.md) e [spec do Ciclo 1](.specify/specs/g04-1/spec.md). |
| ADRs | [Decisões arquiteturais](docs/adr/README.md) e [visualização no portal](https://adryrocha.github.io/accounting-agent/#adrs). |

## Estudos e roadmap dos ciclos

[![Prévia do Markmap das aulas e do desafio do Ciclo 1](docs/assets/identidade/markmap.png)](https://adryrocha.github.io/accounting-agent/#estudos)

[Abrir Markmap interativo](https://adryrocha.github.io/accounting-agent/#estudos) · [Fonte Markdown do mapa](docs/curso/mapa-aulas.md)

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#DBEAFE","primaryTextColor":"#0B162C","primaryBorderColor":"#153C65","lineColor":"#2563EB"}}}%%
flowchart LR
    C1["Ciclo 1 · concluído"] --> C2["Ciclo 2 · planejado"] --> C3["Ciclo 3 · planejado"]
    C3 --> C4["Ciclo 4 · planejado"] --> C5["Ciclo 5 · planejado"] --> C6["Ciclo 6 · planejado"]
    classDef current fill:#153C65,stroke:#46C5ED,color:#F8FAFC
    class C1 current
```

[Roadmap interativo](https://adryrocha.github.io/accounting-agent/#roadmap) · [Marcos e evidências](docs/roadmap.md)

## Autoria, referências e licença

Projeto de **AdryRocha**, desenvolvido no contexto do I2A2 Brasil. As referências acadêmicas e a origem das evidências ficam nos [registros dos Gates](docs/README.md#gates-e-evidências). O repositório registra sínteses autorais e evidências dos exercícios desenvolvidos. O código do projeto é distribuído sob a [licença MIT](LICENSE).
