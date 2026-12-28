# Roadmap

O AccountingAgent segue seis ciclos no mesmo monorepo, com evolução sujeita a escopo aprovado por Gate. Requisitos oficiais dos ciclos futuros serão registrados quando disponibilizados.

```mermaid
%%{init: {"theme":"base","themeVariables":{"primaryColor":"#DBEAFE","primaryTextColor":"#0B162C","primaryBorderColor":"#153C65","lineColor":"#2563EB"}}}%%
flowchart LR
    A["Ciclo 1 · concluído"] --> B["Ciclo 2 · planejado"] --> C["Ciclo 3 · planejado"]
    C --> D["Ciclo 4 · planejado"] --> E["Ciclo 5 · planejado"] --> F["Ciclo 6 · planejado"]
    classDef complete fill:#153C65,stroke:#46C5ED,color:#F8FAFC
    class A complete
```

[Linha do tempo interativa](https://adryrocha.github.io/accounting-agent/#roadmap)

## Marcos acadêmicos

| Marco | Evidência |
| --- | --- |
| Aula 1 | Experimentos de variabilidade, ausência de informação e efeito de contexto. [G01](gates/G01.md) |
| Aula 2 | Resultados acadêmicos informados, com saídas estruturadas e decisões em loop. [Notas da Aula 2](curso/aula-02-notas-de-estudo.md) |
| Aula 3 | Quatro notebooks concluídos e oito testes oficiais aprovados no exercício principal. Foram relatadas quatro chamadas reais, 1.906 tokens observados e custo estimado de USD 0,0002502 pelas tarifas didáticas. |
| Demais ciclos | Evolução planejada conforme requisitos oficiais e autorização dos Gates correspondentes. |

Os números da Aula 3 descrevem a execução acadêmica informada. Os cenários e as condições das execuções acadêmicas e locais têm escopos próprios, sem protocolo comum de comparação.

## Marcos do projeto

| Marco | Estado |
| --- | --- |
| v0.1.0 | Integração inicial com LLM, sete testes offline aprovados e cinco chamadas reais nos experimentos. |
| v0.2.0 | Agent Loop, estado, saída estruturada, controle de orçamento, validação determinística e aprovação humana. Validação integrada com 107 testes offline aprovados e uma execução real registrada. |
| v0.3.0 | Baseline publicado conforme GPUB.4. Function Calling, catálogo autorizado, tratamento de erros e estorno com preservação do histórico. 157 testes offline e uma execução real supervisionada. [G03](gates/G03.md) |
| G03-A | Publicado após a v0.3.0, com 173 testes offline e oito critérios acadêmicos atendidos. [G03-A](gates/G03-A.md) |
| v0.4.0 | Publicada. 192 testes offline e três operações fictícias concluídas em validação real supervisionada. [G04.6](gates/G04.6.md) |
| Engenharia e documentação | ADRs, mapa autoral, especificações e portal estático preparados no GDOC.1. [GDOC.1](gates/GDOC.1.md) |
| Reprodutibilidade | Laboratório experimental e integração contínua com testes offline, sem chamadas reais à API. |
| Portfólio | GitHub Pages operacional. A publicação do conteúdo atualizado do portal segue o workflow manual. [Operação do portal](../site/README.md) |

A [arquitetura atual](arquitetura.md) descreve os caminhos JSON e Function Calling. Os itens planejados têm execução condicionada à aprovação humana.
