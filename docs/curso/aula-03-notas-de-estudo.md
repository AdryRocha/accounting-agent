# Aula 3 — Tools e Function Calling

Esta síntese reúne conceitos aplicados no AccountingAgent. A responsável informou quatro notebooks concluídos e oito testes oficiais aprovados no exercício principal. Na execução acadêmica foram quatro chamadas, 1.906 tokens observados e custo didático estimado de USD 0,0002502.

## Do contrato ao efeito

O JSON Schema descreve os argumentos da ferramenta e o contrato Pydantic os valida na aplicação. Montantes viajam como texto decimal e são convertidos para `Decimal`. O modelo propõe uma chamada. A aplicação seleciona uma ferramenta autorizada, aplica as regras do domínio e devolve o resultado em uma mensagem correlacionada pelo ID da chamada.

O protocolo admite resultados de erro quando o identificador pode ser correlacionado. A aplicação limita retentativas a leituras transitórias seguras e encerra chamadas ao modelo diante de consumo desconhecido. A identidade da operação é controlada pela aplicação e evita duplicação de efeitos mesmo que o modelo mude o identificador.

## Supervisão e evidências

Propostas podem pausar para aprovação. O estorno integral fictício sempre exige aprovação e preserva o original em memória. A v0.3.0 candidata passou em 157 testes offline. Sua validação real registrou R$ 890,00 após aprovação explícita e terminou sem estorno. [G03](../gates/G03.md) · [Resultados](../experimentos.md#aula-3--function-calling)
