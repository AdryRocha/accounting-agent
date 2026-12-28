# Arquitetura do AccountingAgent

O AccountingAgent processa uma descrição fictícia e fatos estruturados fornecidos pela aplicação. O modelo propõe uma ação. O Agent Loop controla sua admissibilidade e aplica as regras do exercício.

| Componente | Responsabilidade |
| --- | --- |
| [Configuração](../src/accounting_agent/config.py) e [cliente](../src/accounting_agent/llm/client.py) | Configuração local da integração, limite de saída, timeout e retentativas automáticas desativadas. |
| [Prompts](../src/accounting_agent/llm/prompts.py) e [adaptador](../src/accounting_agent/llm/structured.py) | Contexto Markdown, modo JSON e preparação da resposta com metadados de uso. |
| [Schemas](../src/accounting_agent/schemas.py) | Validação de estrutura, ação e argumentos, incluindo montantes em `Decimal`. |
| [Loop](../src/accounting_agent/agents/loop.py) e [estado](../src/accounting_agent/agents/state.py) | Iterações, histórico, ações permitidas, aprovação e motivos de parada. |
| [Ferramentas](../src/accounting_agent/tools/accounting.py) e [plano de contas](../src/accounting_agent/chart_of_accounts.py) | Consulta, validação referencial e registro fictício em memória. |
| [Orçamento](../src/accounting_agent/llm/budget.py) | Estimativa preventiva, uso observado e suspensão por limite ou consumo desconhecido. |
| [Validação integrada](../src/accounting_agent/llm/integration_validation.py) | Ponto de entrada offline por padrão, com telemetria estruturada por tentativa. |

## Adaptadores e regras compartilhadas

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#DBEAFE","primaryTextColor":"#0B162C","primaryBorderColor":"#2563EB","lineColor":"#2563EB","edgeLabelBackground":"#F8FAFC"}}}%%
flowchart LR
    F["Fatos fictícios e estado"] --> L["Agent Loop"]
    L --> O["Orçamento preventivo"]
    O --> J["Adaptador JSON Mode"]
    O --> N["Adaptador Function Calling"]
    O -->|Sem margem| X["Encerra com motivo"]
    J --> C["Contabiliza uso antes da ação"]
    N --> C
    C -->|Limite ou consumo desconhecido| X
    C -->|Margem disponível| V["Pydantic e regras determinísticas"]
    V --> A["Ação autorizada"]
    A -->|Aprovação exigida| H["Decisão humana"]
    A -->|Sem pausa| R["Observação ou ToolMessage"]
    H --> R
    R --> L
```

O [adaptador JSON](../src/accounting_agent/llm/structured.py) valida a decisão estruturada da Aula 2. O [adaptador nativo](../src/accounting_agent/llm/tool_calling.py) valida uma chamada por turno no [catálogo de seis ferramentas](../src/accounting_agent/tools/registry.py). Os dois caminhos reutilizam loop, orçamento e regras. No caminho nativo, o resultado da proposta pendente é emitido com o identificador da chamada após a decisão humana.

## Ciclo de aprovação

```mermaid
%%{init: {"theme":"base","themeVariables":{"actorBkg":"#DBEAFE","actorTextColor":"#0B162C","actorBorder":"#2563EB","signalColor":"#2563EB","signalTextColor":"#153C65","labelBoxBkgColor":"#F8FAFC","labelTextColor":"#0B162C","loopTextColor":"#153C65"}}}%%
sequenceDiagram
    participant M as Modelo ou simulação
    participant L as Agent Loop
    participant T as Ferramenta contábil
    participant S as Supervisão humana
    M-->>L: Decisão estruturada de proposta
    L->>T: Confere fatos, contas consultadas e evidência
    T-->>L: Proposta fictícia validada
    alt A política exige aprovação
        L-->>S: Pausa com solicitação vinculada à proposta
        alt Aprovação da solicitação pendente
            S->>L: Resolve a solicitação
            L->>T: Registra lançamento fictício
        else Rejeição da solicitação pendente
            S->>L: Rejeita a proposta
            L->>L: Encerra por rejeição
        end
    else A política libera o registro
        L->>T: Registra lançamento fictício
    end
```

A validação da proposta é pré-requisito para o fluxo mostrado. A ferramenta verifica se as contas consultadas e o valor correspondem aos fatos e se o trecho apontado consta na descrição. A presença textual delimita a origem da evidência. Sua pertinência depende do cenário. Aplica-se um único lançamento original por execução. O estorno integral acrescenta uma contrapartida vinculada ao original e sempre exige aprovação humana. Ao finalizar, o loop confirma o lançamento e, quando o cenário exigir, o estorno.

O caminho com orçamento prepara a chamada localmente, compara a projeção com a margem, contabiliza o consumo observado após a resposta e só então processa a decisão. Respostas inválidas podem gerar consumo. Na falta de métricas válidas, o loop conserva o subtotal conhecido e bloqueia novas chamadas. Limites de iteração, erros consecutivos e repetição sem progresso também podem encerrar a execução. [Critérios e evidências do G02](gates/G02.md)

## Ciclo 1 · Planning & Execution

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#DBEAFE","primaryTextColor":"#0B162C","primaryBorderColor":"#2563EB","lineColor":"#2563EB","edgeLabelBackground":"#F8FAFC"}}}%%
flowchart TD
    A["Enunciado livre e premissa separada"] --> P["Planner JSON via LangChain"]
    P --> B["Mede uso no orçamento compartilhado"]
    B --> V{"Plano válido e informação suficiente?"}
    V -->|Não| S["Encerra com motivo e histórico"]
    V -->|Sim| R["Registra plano no histórico"]
    R --> C["Function Calling · consulta o catálogo oficial"]
    C --> D["Valida a etapa e as partidas em Decimal"]
    D -->|Falha| S
    D -->|Proposta válida| H{"Aprovação humana"}
    H -->|Rejeitada| S
    H -->|Aprovada| E["Registra um lançamento em memória"]
    E --> F["Function Calling · finalizar"]
    F --> T["Relatório com resultado, histórico e justificativa"]
    classDef checkpoint fill:#153C65,stroke:#46C5ED,color:#F8FAFC
    class V,H,S checkpoint
```

O [Planner](../src/accounting_agent/llm/planner.py) emite um plano JSON ou uma pergunta. O [PlanningLoop](../src/accounting_agent/agents/planning_loop.py) reutiliza o Agent Loop e mede o consumo antes de interpretar cada retorno. O Executor habilita uma ferramenta por etapa. O catálogo oficial chega no resultado de `consultar_plano_de_contas`. A proposta aguarda aprovação depois da conferência de contas, evidência e igualdade entre débitos e créditos.

Falhas recuperáveis podem manter a etapa pendente, conforme a política. Nas sessões reais registradas, a política interrompeu na primeira falha e limitou cada operação a seis iterações incluindo o Planner. Os artefatos [Archify](../site/README.md) e o diagrama Mermaid representam essa sequência. [Matriz e evidências](gates/G04.6.md)
