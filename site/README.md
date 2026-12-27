# Portal estático do AccountingAgent

O GDOC.1 prepara um artefato para futura publicação no GitHub Pages. O portal usa verde para execução, âmbar para pontos de decisão e a mesma hierarquia de navegação do README. Os dois temas respeitam a preferência do sistema e permitem seleção manual.

## Gerar e abrir localmente

```bash
python3 site/build.py /tmp/accounting-portal-gdoc1
python3 site/verify.py /tmp/accounting-portal-gdoc1
python3 -m http.server 8000 --bind 127.0.0.1 --directory /tmp/accounting-portal-gdoc1
```

Abra `http://127.0.0.1:8000/`. Escolha um diretório de saída novo em cada build. O gerador usa uma lista explícita de arquivos para o portal, a árvore de estudos, os ADRs selecionados, os Gates e os dois HTML do Archify com seus avisos. Os links de código apontam para tags publicadas. Os indicadores da v0.4.0 distinguem testes offline de sessões reais. A base de identificação acadêmica fica fora da lista publicável e do Git.

## Ferramentas avaliadas

| Ferramenta | Versão, licença e uso |
| --- | --- |
| Markmap | [markmap-view 0.18.12](https://github.com/markmap/markmap/tree/v0.18.12), [MIT](https://cdn.jsdelivr.net/npm/markmap-view@0.18.12/LICENSE), e [D3 7.9.0](https://cdn.jsdelivr.net/npm/d3@7.9.0/LICENSE), ISC. A visualização carrega somente por ação do visitante. Os scripts do CDN têm versão exata e Subresource Integrity. A árvore HTML expansível permanece disponível offline e por teclado. |
| Archify | [v3.4.0](https://github.com/tt-a1i/archify/releases/tag/v3.4.0), [Apache-2.0](https://github.com/tt-a1i/archify/blob/v3.4.0/LICENSE). A CLI com Node isolado 24.11.1 validou e gerou dois HTML interativos. As fontes JSON ficam em [site/diagrams](diagrams/). O pacote inclui os HTML com o bloco de contatos de feedback removido, os avisos de redistribuição e os diagramas nativos. |
| Navegador de verificação | [Playwright 1.57.0](https://github.com/microsoft/playwright/tree/v1.57.0), [Apache-2.0](https://github.com/microsoft/playwright/blob/v1.57.0/LICENSE), com Chromium Headless Shell 143.0.7499.4 obtido pelo próprio Playwright. Foi usado somente em ambiente temporário. |
| GitHub Spec Kit | [v1.5.1](../docs/sdd.md), MIT. Avaliação documental e adaptação local dos artefatos Markdown. |

Para revisar os diagramas Archify, use a CLI da versão indicada em ambiente isolado com Node 18 ou superior. Os comandos abaixo assumem que `$GDOC_ARCHIFY_ROOT` aponta para a pasta `archify` extraída da release. `preview` gera um arquivo independente e inicia visualização em loopback. Encerre o processo com Ctrl+C após a revisão.

```bash
node "$GDOC_ARCHIFY_ROOT/bin/archify.mjs" validate architecture site/diagrams/arquitetura.architecture.json
node "$GDOC_ARCHIFY_ROOT/bin/archify.mjs" validate workflow site/diagrams/agent-loop.workflow.json
node "$GDOC_ARCHIFY_ROOT/bin/archify.mjs" preview architecture site/diagrams/arquitetura.architecture.json /tmp/arquitetura.html
node "$GDOC_ARCHIFY_ROOT/bin/archify.mjs" preview workflow site/diagrams/agent-loop.workflow.json /tmp/agent-loop.html
```

## Atualizar a cada Gate

1. Verifique quais resultados foram aprovados localmente e quais estão publicados. Atualize os índices, o roadmap e apenas a seção correspondente do portal.
2. Quando houver uma nova aula estudada, mova sua posição na lista de [estudos](../docs/curso/mapa-aulas.md) para a seção estudada e mantenha a numeração de 1 a 24. Selecione apenas sínteses originais.
3. Vincule decisões aos ADRs e aos módulos. Atualize o diagrama interativo e revise o Mermaid quando o fluxo mudar.
4. Gere um artefato novo. Confira links e âncoras, temas, navegação de teclado e largura móvel. Revise a lista de arquivos e inspecione integralmente o artefato para remover credenciais, dados pessoais, logs e material do curso.
5. Registre no Gate a versão publicada de referência, o resultado local e toda verificação pendente.

## Preparação para GitHub Pages

O [workflow](../.github/workflows/pages.yml) é manual e inicia em modo de verificação por padrão. O job de build usa acesso de leitura e envia somente a saída conferida pelo verificador. O deploy fica restrito ao branch padrão e ao input `deploy`.

Após autorização final, configure a fonte de Pages como **GitHub Actions** e revise as proteções do ambiente `github-pages`. Execute primeiro com `deploy=false` para revisar o artefato. A execução com `deploy=true` usa apenas permissões de escrita em Pages e emissão de identidade OIDC. Consulte o [fluxo oficial](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
