# Arquitetura da v0.2.0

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

## Ciclo de aprovação

```mermaid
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

A validação da proposta é pré-requisito para o fluxo mostrado. A ferramenta verifica se as contas consultadas e o valor correspondem aos fatos e se o trecho apontado consta na descrição. A presença textual delimita a origem da evidência. Sua pertinência depende do cenário. Aplica-se um único registro por execução. Quando o loop recebe a ação de finalizar, confirma que o registro existe.

O caminho com orçamento prepara a chamada localmente, compara a projeção com a margem, contabiliza o consumo observado após a resposta e só então processa a decisão. Respostas inválidas podem gerar consumo. Na falta de métricas válidas, o loop conserva o subtotal conhecido e bloqueia novas chamadas. Limites de iteração, erros consecutivos e repetição sem progresso também podem encerrar a execução. [Critérios e evidências do G02](gates/G02.md)
