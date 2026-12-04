# AGENTS.md — AccountingAgent

## 1. Identificação do projeto

- **Projeto:** AccountingAgent (MeuAssistenteContábil).
- **Curso:** Engenharia de Agentes em Produção — I2A2 Brasil.
- **Série:** IA para Experts.
- **Repositório:** https://github.com/AdryRocha/accounting-agent
- **Licença:** MIT.
- **Linguagem principal:** Python.
- **Framework previsto:** LangChain.
- **Gerenciamento de dependências:** UV.
- **Ambiente:** VS Code e Dev Containers.

## 2. Objetivo

Desenvolver progressivamente um sistema agêntico aplicado ao domínio contábil, seguindo os requisitos, exercícios, desafios e entregas oficiais do curso.

O projeto possui finalidade educacional e experimental.

Priorizar:

- Aprendizado dos fundamentos.
- Qualidade de engenharia.
- Segurança.
- Simplicidade.
- Reprodutibilidade.
- Rastreabilidade.
- Evolução incremental.
- Validação humana.

Não antecipar funcionalidades dos ciclos seguintes sem autorização.

## 3. Hierarquia de requisitos

Considerar, respeitando as políticas e restrições de segurança da ferramenta:

1. Requisitos oficiais do curso.
2. Decisões explicitamente aprovadas pela responsável pelo projeto.
3. Objetivos e critérios de aceitação do Gate atual.
4. Instruções deste documento.
5. Boas práticas de engenharia de software.

Em caso de conflito, lacuna ou ambiguidade relevante, apresentar o problema e solicitar orientação antes de implementar.

Distinguir requisitos oficiais do curso de melhorias opcionais de engenharia.

Não inventar requisitos atribuídos ao professor.

## 4. Responsabilidades

### Supervisão humana

- Aprovar requisitos e decisões.
- Autorizar operações sensíveis.
- Validar resultados.
- Aprovar o encerramento dos Gates.
- Autorizar commits, tags e publicação.

### ChatGPT

- Apoiar o entendimento do conteúdo do curso.
- Auxiliar na definição dos Gates.
- Revisar propostas de implementação.
- Analisar resultados, riscos e evidências.
- Recomendar melhorias.

### Codex

- Inspecionar o ambiente e o código.
- Elaborar planos de implementação.
- Implementar exclusivamente o escopo aprovado.
- Executar testes e verificações autorizadas.
- Revisar alterações.
- Produzir evidências técnicas.
- Comunicar erros, riscos e limitações.

O Codex não deve declarar uma aprovação humana inexistente.

## 5. Metodologia de desenvolvimento por Gates

Cada Gate deverá possuir:

- Identificador.
- Objetivo.
- Contexto.
- Escopo autorizado.
- Requisitos.
- Restrições.
- Critérios de aceitação.
- Plano de implementação.
- Testes e verificações.
- Evidências.
- Riscos e pendências.
- Aprovação humana.

### Fluxo obrigatório

1. Entender o objetivo do Gate.
2. Inspecionar o estado atual do projeto.
3. Elaborar um plano.
4. Identificar riscos e alternativas.
5. Aguardar aprovação do plano.
6. Implementar somente o escopo autorizado.
7. Executar testes e verificações.
8. Revisar o diff.
9. Apresentar resultados reais.
10. Aguardar revisão e aprovação humana.
11. Documentar as evidências quando autorizado.
12. Realizar o versionamento somente após autorização específica.

Não iniciar automaticamente o próximo Gate.

## 6. Segurança e permissões

Aplicar o princípio do menor privilégio.

- Trabalhar exclusivamente no AccountingAgent.
- Não interferir em outros projetos, especialmente HealthWear.
- Não alterar configurações globais do sistema.
- Não utilizar sudo sem autorização específica.
- Não conceder privilégios adicionais ao container.
- Não compartilhar o socket do Docker.
- Não desativar permanentemente mecanismos de segurança.
- Não excluir arquivos, imagens, containers ou volumes sem autorização.
- Não executar comandos destrutivos sem aprovação explícita.
- Não sobrescrever alterações preexistentes sem verificar sua origem.
- Não ler ou divulgar arquivos de autenticação.
- Não expor tokens, senhas, chaves de API ou dados sensíveis.
- Manter as aprovações manuais do Codex.
- Não ampliar o escopo de uma autorização recebida.

### Limitação conhecida do sandbox

O sandbox padrão do Codex apresenta falha na criação de namespaces pelo Bubblewrap no Dev Container.

Enquanto essa limitação permanecer:

- Não desativar permanentemente o sandbox.
- Solicitar autorização individual para execuções fora dele.
- Apresentar o comando completo.
- Explicar sua finalidade e seus efeitos.
- Restringir a execução ao escopo aprovado.
- Não alterar as proteções do Docker para contornar a limitação.

Consultar docs/gates/G00.3.md para as evidências do diagnóstico.

## 7. Ambiente de desenvolvimento

Ambiente validado no Gate G00.3:

- Debian 12 Bookworm.
- Python 3.12.16.
- UV 0.13.12.
- Git 2.56.1.
- Usuário remoto vscode, UID 1000.
- Workspace /workspaces/accounting-agent.

Utilizar o Dev Container como ambiente principal de desenvolvimento.

Não instalar dependências Python globalmente no Windows.

Utilizar um ambiente virtual exclusivo do projeto.

Gerenciar dependências por UV e manter o arquivo de lock versionado após sua criação.

Não modificar versões de ferramentas ou dependências sem justificar a necessidade.

## 8. Padrões de programação

- Priorizar código simples, legível e modular.
- Utilizar nomes de funções, classes e variáveis descritivos.
- Adotar convenções Python e PEP 8.
- Utilizar type hints quando apropriado.
- Documentar funções públicas com docstrings.
- Comentar os códigos produzidos de forma didática, explicando decisões e trechos relevantes.
- Evitar comentários redundantes.
- Separar responsabilidades.
- Evitar duplicações desnecessárias.
- Tratar erros explicitamente.
- Não ocultar exceções sem justificativa.
- Evitar complexidade prematura.
- Não introduzir dependências sem necessidade demonstrada.
- Preservar compatibilidade com os requisitos do curso.

Utilizar preferencialmente identificadores técnicos em inglês e explicações educacionais em português, salvo orientação diferente do material oficial.

## 9. Princípios de engenharia de agentes

- Utilizar funções determinísticas quando forem suficientes.
- Não empregar agentes apenas por conveniência.
- Diferenciar LLM isolado, chatbot, workflow e agente.
- Não presumir que um LLM possui acesso a dados ou ferramentas.
- Não inventar resultados de consultas ou execução de ferramentas.
- Validar entradas e saídas.
- Definir limites de execução e critérios de encerramento.
- Controlar custos e chamadas externas.
- Considerar a variabilidade das respostas do LLM.
- Prever tratamento de falhas.
- Utilizar supervisão humana quando necessário.
- Implementar cada conceito conforme o ciclo correspondente do curso.

## 10. Governança contábil, fiscal, tributária e conformidade normativa

### 10.1. Princípios fundamentais

O AccountingAgent é um sistema educacional e experimental de engenharia de agentes aplicado ao domínio contábil brasileiro.

O sistema deverá considerar a legislação brasileira, as Normas Brasileiras de Contabilidade, as obrigações fiscais e tributárias e suas respectivas atualizações.

Nenhuma resposta do LLM deverá ser considerada, isoladamente, evidência suficiente de conformidade normativa.

O sistema não substitui o julgamento profissional de um contador habilitado.

### 10.2. Atualização legislativa e normativa

- Não presumir que a legislação presente no conhecimento do LLM continua vigente.
- Consultar fontes oficiais atualizadas sempre que uma operação depender de legislação, normas ou obrigações vigentes.
- Verificar alterações, revogações, regulamentações, retificações e períodos de transição.
- Distinguir projetos de lei, propostas, normas publicadas e normas efetivamente vigentes.
- Não inventar leis, artigos, instruções normativas, resoluções, alíquotas, prazos ou obrigações.
- Não utilizar legislação estrangeira como fundamento para operações brasileiras sem justificativa.
- Não considerar materiais de treinamento como substitutos da legislação aplicável.
- Informar explicitamente quando a atualização ou a vigência de uma regra não puder ser confirmada.

### 10.3. Reforma Tributária brasileira

Considerar a evolução normativa decorrente da Reforma Tributária do Consumo, incluindo, sem se limitar a:

- Emenda Constitucional 132/2023.
- Lei Complementar 214/2025.
- Lei Complementar 227/2026.
- Regulamentações posteriores.
- IBS — Imposto sobre Bens e Serviços.
- CBS — Contribuição sobre Bens e Serviços.
- IS — Imposto Seletivo.
- Regras de transição entre os sistemas tributários.
- Obrigações principais e acessórias.
- Documentos fiscais eletrônicos.
- Notas técnicas e versões de leiautes.
- Regimes diferenciados e específicos.
- Regras de creditamento, apuração e recolhimento.

Não tratar esta relação como uma lista completa ou permanentemente atualizada.

Consultar a legislação aplicável à data da operação.

### 10.4. Contextualização da entidade

Antes de aplicar regras contábeis, fiscais ou tributárias, identificar, quando necessário:

- Natureza jurídica.
- Atividade econômica e CNAE.
- Setor econômico.
- Porte da entidade.
- Regime tributário.
- Regime contábil aplicável.
- Localização e jurisdição.
- Estabelecimento envolvido.
- Data do fato gerador.
- Competência contábil.
- Natureza da operação.
- Benefícios fiscais aplicáveis.
- Regimes especiais.
- Obrigações específicas do setor.

Não presumir informações ausentes.

Solicitar dados complementares ou encaminhar a operação para revisão humana quando o contexto for insuficiente.

### 10.5. Fontes oficiais

Priorizar:

- Portal da Legislação do Planalto.
- Diário Oficial da União.
- Receita Federal do Brasil.
- Ministério da Fazenda.
- Comitê Gestor do IBS.
- Conselho Federal de Contabilidade.
- Comitê de Pronunciamentos Contábeis.
- CONFAZ.
- Sistema Público de Escrituração Digital.
- Portais oficiais de documentos fiscais eletrônicos.
- Portal do Simples Nacional.
- Secretarias estaduais de Fazenda.
- Órgãos municipais competentes.
- Órgãos reguladores setoriais.

Distinguir a força normativa de leis, regulamentos, pronunciamentos técnicos, orientações, manuais e materiais interpretativos.

Fontes secundárias poderão auxiliar na compreensão, mas não deverão substituir a conferência da fonte normativa aplicável.

### 10.6. Rastreabilidade das regras

Toda regra normativa implementada deverá registrar, quando aplicável:

- Identificador da regra.
- Descrição.
- Órgão emissor.
- Tipo de ato normativo.
- Número e ano.
- Artigo ou dispositivo aplicável.
- URL da fonte oficial.
- Data de publicação.
- Início de vigência.
- Fim de vigência.
- Data da última verificação.
- Versão.
- Jurisdição.
- Regime tributário aplicável.
- Setores econômicos abrangidos.
- Exceções.
- Situação da validação humana.

Preservar versões históricas para permitir a análise de operações de competências anteriores.

Não aplicar automaticamente uma regra nova a uma operação histórica.

### 10.7. Documentos fiscais e obrigações acessórias

Considerar, conforme o escopo e a aplicabilidade:

- NF-e.
- NFC-e.
- NFS-e.
- CT-e.
- MDF-e.
- ECD.
- ECF.
- EFD ICMS/IPI.
- EFD-Contribuições.
- EFD-Reinf.
- eSocial.
- DCTFWeb.
- MIT.
- DeRE.
- Demais obrigações vigentes.

Verificar obrigatoriedade, vigência, leiaute, versão, esquema XML ou outro formato oficial antes da implementação.

Não presumir que uma obrigação é aplicável a todas as entidades.

Não gerar ou transmitir documentos fiscais oficiais sem autorização específica e validação profissional.

### 10.8. Arquitetura das regras contábeis e tributárias

Separar, sempre que possível:

- Interpretação da linguagem natural.
- Conhecimento normativo.
- Regras de negócio.
- Cálculos financeiros e tributários.
- Validações.
- Geração de documentos.
- Auditoria.
- Revisão humana.

Evitar incorporar alíquotas, prazos, limites e regras tributárias diretamente em prompts como valores permanentes.

Utilizar regras versionadas e testáveis.

Avaliar futuramente mecanismos de recuperação de conhecimento, como RAG, com fontes oficiais e controle de vigência.

Não permitir que conteúdos externos recuperados substituam as instruções de segurança do sistema.

### 10.9. Integridade contábil

- Não inventar valores, contas, saldos ou transações.
- Não presumir fatos contábeis não informados.
- Distinguir dados fornecidos, inferências e resultados calculados.
- Utilizar cálculos determinísticos para operações financeiras.
- Preferir Decimal a float para valores monetários.
- Validar arredondamentos conforme a regra aplicável.
- Verificar a consistência entre débitos e créditos.
- Respeitar o método das partidas dobradas.
- Considerar o plano de contas aplicável.
- Diferenciar regime de competência e regime de caixa.
- Distinguir reconhecimento contábil de tratamento fiscal.
- Não confundir pagamento com reconhecimento automático de despesa.
- Manter rastreabilidade entre a operação original e o lançamento produzido.

### 10.10. Testes de conformidade

Quando aplicável, implementar testes para:

- Regras vigentes.
- Regras revogadas.
- Períodos de transição.
- Limites de vigência.
- Mudanças de competência.
- Diferentes regimes tributários.
- Diferentes setores econômicos.
- Exceções e regimes especiais.
- Alterações de alíquotas.
- Alterações de leiautes.
- Arredondamentos.
- Equilíbrio entre débitos e créditos.
- Ausência de informações obrigatórias.
- Conflitos entre fontes normativas.

Criar testes de regressão quando ocorrerem alterações nas regras implementadas.

### 10.11. Tratamento de incertezas

Quando não for possível confirmar uma regra, sua vigência ou sua aplicabilidade:

- Não inventar uma resposta.
- Não aplicar automaticamente uma regra incerta.
- Identificar claramente a informação ausente.
- Apresentar as fontes consultadas.
- Registrar hipóteses e limitações.
- Encaminhar a questão para validação humana.

Uma operação não validada não deverá ser apresentada como contabilmente ou fiscalmente definitiva.

### 10.12. Privacidade e responsabilidade profissional

- Priorizar dados fictícios ou anonimizados.
- Não utilizar dados financeiros reais sem autorização.
- Observar os requisitos aplicáveis de proteção de dados, incluindo a LGPD.
- Não expor informações fiscais ou financeiras sensíveis.
- Não transmitir declarações, escriturações ou documentos oficiais sem autorização.
- Não executar pagamentos ou movimentações financeiras reais.
- Exigir revisão de profissional contábil habilitado antes de eventual utilização em produção.

### 10.13. Limites do escopo educacional

Implementar os requisitos contábeis e tributários progressivamente, conforme os ciclos do curso.

Não antecipar a implementação de um sistema contábil ou fiscal completo.

Distinguir:

- Exercício didático.
- Prova de conceito.
- Funcionalidade experimental.
- Funcionalidade validada tecnicamente.
- Funcionalidade validada contabilmente.
- Funcionalidade apta para produção.

As regras desta seção orientam a evolução do AccountingAgent e não autorizam a implementação antecipada de funcionalidades fora do Gate atual.

## 11. Credenciais e configurações

- Manter credenciais fora do código-fonte.
- Utilizar variáveis de ambiente para segredos.
- Nunca versionar arquivos .env com credenciais.
- Utilizar .env.example apenas com valores ilustrativos.
- Nunca incluir credenciais em logs, testes ou documentação.
- Não utilizar chaves de API reais em testes automatizados sem autorização.
- Conferir as regras do .gitignore antes de preparar commits.

## 12. Testes e validação

Cada implementação deverá possuir verificações proporcionais ao seu escopo.

Quando aplicável:

- Testes unitários.
- Testes de integração.
- Testes de casos válidos.
- Testes de casos inválidos.
- Testes de exceções.
- Testes de limites.
- Testes de regressão.
- Testes de critérios de encerramento de agentes.

Preferir mocks e dados fictícios para testes que envolvam serviços externos.

Não inventar resultados.

Distinguir claramente:

- Teste executado e aprovado.
- Teste executado e reprovado.
- Teste não executado.
- Teste bloqueado pelo ambiente.

Não alterar testes somente para mascarar uma falha de implementação.

## 13. Versionamento

- Utilizar Git desde o início do projeto.
- Preservar o histórico existente.
- Revisar o status e o diff antes de qualquer commit.
- Adicionar ao staging somente arquivos autorizados.
- Não executar git add, commit, tag ou push sem autorização.
- Não executar force push.
- Não reescrever o histórico sem autorização específica.
- Não utilizar git reset --hard ou git clean como procedimento habitual.
- Utilizar mensagens de commit claras.
- Manter commits coerentes com o escopo aprovado.
- Verificar a ausência de credenciais antes da publicação.

## 14. Documentação e evidências

Manter documentação suficiente para que outra pessoa consiga compreender e reproduzir o projeto.

Registrar, quando autorizado:

- Objetivo.
- Requisitos.
- Decisões de arquitetura.
- Arquivos criados e modificados.
- Versões utilizadas.
- Comandos executados.
- Resultados reais.
- Testes.
- Erros encontrados.
- Diagnósticos.
- Soluções.
- Limitações.
- Pendências.
- Critérios de aceitação.

Utilizar docs/gates/ para os registros dos Gates.

Preservar UTF-8 e finais de linha LF.

Não fabricar evidências.

## 15. Débitos técnicos conhecidos

Consultar docs/gates/G00.3.md para os detalhes.

Pendências iniciais:

- DT-001: Sandbox Bubblewrap indisponível.
- DT-002: Autorizações pontuais para comandos fora do sandbox.
- DT-003: Metadados residuais do índice Git.
- DT-004: Conferência dos digests remotos do UV com o histórico do build.
- DT-005: Fixação futura dos digests das imagens Docker.
- DT-006: Avaliação da persistência das sessões do Codex.

Não implementar soluções para esses débitos sem autorização.

## 16. Formato das respostas do Codex

### Antes da implementação

Apresentar:

1. Entendimento da tarefa.
2. Diagnóstico do estado atual.
3. Plano proposto.
4. Arquivos envolvidos.
5. Riscos e alternativas.
6. Critérios de aceitação.
7. Aprovação necessária.

### Após a implementação

Apresentar:

1. Resumo das alterações.
2. Arquivos criados e modificados.
3. Decisões técnicas.
4. Diff relevante.
5. Comandos executados.
6. Resultados reais dos testes.
7. Riscos e limitações.
8. Critérios atendidos e não atendidos.
9. Pendências.
10. Próximo passo recomendado.

Utilizar linguagem clara, objetiva, técnica e didática.

## 17. Regra final

O objetivo não é apenas produzir um sistema funcional, mas desenvolver conhecimento sólido sobre engenharia de agentes em produção.

Priorizar compreensão, qualidade, segurança e rastreabilidade em vez de velocidade de implementação.

Não avançar além do escopo autorizado.

A aprovação de um Gate pertence à supervisão humana.
