# GDOC.2 — Revisão final do portfólio

GDOC.1 e G03-A foram aprovados na revisão humana. O GDOC.2 prepara a revisão de publicação do portal sem alterar a versão do AccountingAgent.

- A página apresenta AccountingAgent — MeuAssistenteContábil, com navegação para código e evidências. Os registros locais aprovados têm cópias estáticas vinculadas no portal.
- O portal inclui diagramas Archify e seus avisos de redistribuição, diagramas nativos, acesso ao Mermaid e Markmap com uma árvore offline.
- Os gráficos registram 107, 157 e 173 testes nos respectivos marcos. Os tokens e os custos representam duas execuções históricas com cenários e configurações próprios. Os custos são estimativas com tarifas didáticas.
- O workflow builda somente o catálogo publicável e verifica os arquivos antes do upload. A publicação depende de execução manual com autorização final e da configuração do ambiente GitHub Pages.

## Verificações locais

- Regressão offline com 173 testes aprovados. O diff do G03-A corresponde à impressão registrada antes do GDOC.2.
- Build estático com 19 arquivos e 63 destinos verificados em modo offline. A auditoria do artefato procurou padrões de credenciais, dados pessoais e caminhos privados.
- Chromium verificou quatro larguras, temas claro e escuro, oito destinos, nove registros locais, gráficos, roadmap e Markmap com fallback. As duas páginas Archify renderizaram sem pedidos externos.
- O YAML do workflow passou pela validação estrutural local. O build e o deployment remotos seguem pendentes de autorização.
