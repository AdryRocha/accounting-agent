# Governança contábil, fiscal e tributária

O AccountingAgent é educacional e experimental. A v0.2.0 trata lançamentos fictícios em memória com fatos estruturados, plano de contas didático, montantes em `Decimal` e validação determinística. A aplicação confere se o débito, o crédito e o valor propostos correspondem aos fatos informados para a simulação.

## Aplicação a regras brasileiras em ciclos futuros

- Confirmar a natureza da operação, a competência, a data do fato gerador, a jurisdição, o regime aplicável e as informações relevantes da entidade.
- Consultar fontes oficiais pertinentes, como os portais da legislação federal, Receita Federal, CFC, CONFAZ e autoridades estaduais ou municipais. Verificar vigência, revogações, transições e exceções aplicáveis à data da operação.
- Documentar origem, dispositivo, vigência, versão, jurisdição, última verificação e situação da revisão humana quando houver implementação de uma regra. Preservar versões históricas.
- Separar interpretação em linguagem natural, regra de negócio, cálculo determinístico, validação e auditoria. Manter evidência suficiente para relacionar a operação e o lançamento.
- Encaminhar dados insuficientes, fontes conflitantes e aplicabilidade incerta para revisão humana. Usar dados fictícios ou anonimizados nas atividades educacionais.

Uma resposta do modelo é insuficiente como comprovação de conformidade. A validação técnica de um cenário fictício tem alcance educacional. Uso em produção exige escopo próprio, verificação normativa e revisão de profissional contábil habilitado. Escrituração oficial, transmissão de declarações e movimentações financeiras reais ficam fora da versão atual. [Governança do projeto](../AGENTS.md) · [Arquitetura atual](arquitetura.md)
