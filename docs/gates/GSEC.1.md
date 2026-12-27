# GSEC.1 — Mitigação direcionada de dependências

O Gate aprovado remove `orjson 3.13.0` do ambiente Python e atualiza o runtime das Actions de Pages. A versão do AccountingAgent permanece 0.3.0.

## Alterações

- `langsmith` passou de 0.16.6 para 0.16.11 e `langgraph-sdk` de 0.4.14 para 0.4.16. O UV removeu `orjson` e resolveu `meteorjson 3.13.0`. LangChain, as demais entradas de pacote e a política de pré-releases ficaram na configuração de referência. [LangSmith](https://github.com/langchain-ai/langsmith-python/releases) · [LangGraph](https://github.com/langchain-ai/langgraph/releases)
- Os quatro avisos de `orjson` motivaram a substituição da dependência transitiva. A versão original permanece afetada segundo os avisos oficiais. [CVE-2026-120506](https://github.com/advisories/GHSA-x24x-6cph-g679) · [CVE-2026-111182](https://github.com/advisories/GHSA-8w9h-qcf8-jg86) · [CVE-2026-111186](https://github.com/advisories/GHSA-gxwc-9pfr-x84p) · [CVE-2026-111189](https://github.com/advisories/GHSA-xx49-6mph-j9xm)
- `upload-pages-artifact` e `deploy-pages` passaram para v5.0.0 em SHAs oficiais. O primeiro é composto e chama `upload-artifact v7.0.0`, que declara Node 24. O segundo declara Node 24 diretamente. O build usa a biblioteca padrão do Python. [Upload Pages](https://github.com/actions/upload-pages-artifact/releases/tag/v5.0.0) · [Deploy Pages](https://github.com/actions/deploy-pages/releases/tag/v5.0.0)

## Aplicabilidade e risco residual de meteorjson

Os três avisos são moderados, afetam a versão instalada e ainda listam ausência de versão corrigida em 27/12/2026. A avaliação considera os caminhos de execução atuais e o uso educacional.

| Aviso | Avaliação |
| --- | --- |
| [GHSA-qqhf-38q8-r27p](https://github.com/trailofbits/meteorjson/security/advisories/GHSA-qqhf-38q8-r27p) | O CPython 3.12 está no escopo. As dataclasses do agente são declaradas estaticamente e a revisão não identificou geração e serialização de classes transitórias por operação. Permanece risco de retenção de memória se um fluxo futuro adicionar criação dinâmica de dataclasses. |
| [GHSA-qrww-563p-hxwh](https://github.com/trailofbits/meteorjson/security/advisories/GHSA-qrww-563p-hxwh) | O risco é de interrupção do processo durante a serialização de um datetime cujo cálculo de offset lança exceção. Os fluxos revisados recebem texto e dados estruturados da aplicação, sem entrada de objetos de timezone personalizados ou datas convertidas por um fuso fornecido pelo usuário. |
| [GHSA-42ff-wvjr-wm4m](https://github.com/trailofbits/meteorjson/security/advisories/GHSA-42ff-wvjr-wm4m) | O caminho exige serialização de arrays NumPy. A distribuição NumPy está ausente da .venv e o projeto não recebe arquivos NPY nem habilita essa serialização. |

O risco residual é aceitável para o cenário educacional atual, com exposição limitada pelos caminhos revisados. A avaliação deve ser refeita se houver tracing com novos tipos de entrada, execução como serviço persistente ou processamento de dados externos adicional. Os testes de regressão verificam o comportamento existente. A aplicabilidade foi analisada pelos avisos e pelo código, sem reproduzir falhas.

**Acompanhamento.** Revisar advisories e versões do `meteorjson` e o roadmap dos seus consumidores até **30/04/2027**, com nova revisão em caso de aviso relevante. A Trail of Bits informa manutenção até **31/05/2027**. Antes desse prazo, registrar uma atualização corrigida ou uma estratégia de substituição para autorização humana. [Advisories](https://github.com/trailofbits/meteorjson/security) · [Prazo declarado](https://github.com/trailofbits/meteorjson)

## Evidências

- 173 testes offline passaram. `uv lock --offline --prerelease disallow --check` e `uv pip check` passaram. A inspeção do lock, dos metadados instalados e da resolução de imports confirmou a ausência de `orjson`.
- O YAML foi comparado estruturalmente com o baseline. As diferenças são os dois SHAs aprovados. O build do portal gerou 19 arquivos e a auditoria do artefato verificou 63 destinos.
- A verificação do workflow foi local. A validação do runner remoto ocorre em etapa autorizada separadamente.
