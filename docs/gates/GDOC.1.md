# GDOC.1 — Portfólio e documentação do AccountingAgent

O plano foi aprovado pela supervisão humana. O incremento documental parte do G03-A aprovado e mantém separados o baseline publicado, as evidências locais e os estudos futuros.

| Entrega | Evidência |
| --- | --- |
| Portfólio e guia | [README](../../README.md), [índice](../README.md), [guia do código](../guia-do-codigo.md) e [roadmap](../roadmap.md). |
| Spec-Driven Development | [Avaliação do Spec Kit](../sdd.md), constituição e [critérios](../../.specify/specs/gdoc-1/spec.md). |
| Rastreabilidade | [Seis ADRs e template MADR](../adr/README.md), com links para implementação e testes. |
| Estudos | [Mapa autoral](../curso/mapa-aulas.md) com três aulas estudadas e 21 posições planejadas. |
| Diagramas | Dois modelos [Archify](../../site/diagrams/), validados no perfil padrão, e painéis HTML expansíveis no portal. Diagramas Mermaid preservados. |
| GitHub Pages | [Portal, build e processo de atualização](../../site/README.md), preparados para revisão e publicação futura. |

## Verificações

- Os 173 testes offline passaram com plugins externos desabilitados. A impressão SHA-256 do diff de `src/` e `tests/` e a do registro G03-A coincidiram antes e depois do trabalho documental.
- O Chromium verificou os oito destinos da navegação, acionamento por teclado, persistência de tema, larguras de 320, 390, 768 e 1440 px, carregamento do Markmap e fallback quando o CDN foi bloqueado.
- O Archify validou arquitetura e Agent Loop e gerou as duas visualizações em HTML em diretório temporário. O pacote padrão do portal mantém os diagramas HTML nativos.
- A revisão estática conferiu 30 destinos distintos do portal e 124 referências locais da documentação. Os quatro arquivos do pacote passaram pela inspeção de conteúdo e pela busca de padrões de segredos, dados pessoais e referências privadas.
- A regra de exclusão de `site/` passou a permitir explicitamente as fontes do portal. Artefatos e arquivos adicionais nessa pasta continuam ignorados.
- As tags remotas v0.1.0, v0.2.0 e v0.3.0 foram verificadas em leitura. A publicação do portal segue pendente de revisão humana.
