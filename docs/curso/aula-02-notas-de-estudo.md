# Aula 2 — Notas de estudo

Síntese dos conceitos aplicados no AccountingAgent, projeto educacional do curso Engenharia de Agentes em Produção do I2A2 Brasil. Os resultados acadêmicos foram informados pela responsável pelo projeto.

## Prompts, exemplos e saídas estruturadas

Um prompt pode explicitar contexto, papel, instrução, entrada e formato. Separar a descrição da operação das instruções da aplicação ajuda o modelo a identificar o que deve processar. Em zero-shot, a tarefa chega sem respostas exemplificadas. Em few-shot, pares de entrada e saída mostram o formato e o tipo de decisão esperado. Exemplos podem demonstrar como proceder quando faltam informações.

Markdown delimita seções com títulos. XML pode explicitar fronteiras e papéis com tags. Ambos organizam texto. A proteção contra prompt injection também depende de validar resultados e restringir as ações aceitas pela aplicação. Uma descrição com texto que aparenta ser uma instrução continua sendo um dado serializado.

JSON estrutura a resposta. Pydantic valida tipos, campos e argumentos. Um código presente no plano passa pela validação referencial, mas pode ser inadequado à operação. Citar um trecho da descrição permite verificar a origem da evidência. A pertinência desse trecho exige avaliação própria.

## ReAct, estado e execução

ReAct alterna decisão sobre a próxima ação, execução e observação do resultado. No exercício, o histórico guarda decisões operacionais e observações. O estado guarda objetivo, consultas, proposta, autorização, registro e motivo de parada. O decisor recebe um retrato do estado. O código controla quais funções Python podem ser executadas.

Uma consulta que falha pode voltar ao decisor como observação para corrigir a próxima proposta. Erros consecutivos, repetição sem progresso e limite de iterações evitam ciclos indefinidos. Sucesso depende de um resultado confirmado. Pausa, interrupção e registro efetivado são condições distintas. Uma aprovação pode registrar na última iteração enquanto a retomada do loop termina pelo limite.

## Supervisão e orçamento

A aplicação fornece os fatos estruturados da operação fictícia e os utiliza para conferir a proposta. Ambiguidade pede esclarecimento. A aprovação humana pertence à proposta apresentada e é usada uma vez. No modo didático, a pausa ocorre acima do limite configurado. No modo supervisionado, cada proposta exige aprovação explícita.

A verificação de orçamento estima a entrada e reserva a saída máxima antes da chamada. Depois da resposta, a aplicação acumula tokens observados e calcula o custo de referência com Decimal. Uma resposta descartada ainda pode consumir tokens. Se as métricas faltarem, a aplicação conserva o subtotal conhecido e bloqueia a próxima chamada. Projeção, consumo observado e cobrança efetiva são medidas diferentes.

## Relação com sistemas embarcados

O loop pode ser comparado a uma máquina de estados com entradas, transições, saídas autorizadas e condições de parada. O limite de iterações cumpre função semelhante à de um mecanismo de supervisão que evita execução indefinida. Separar proposta probabilística de controle determinístico ajuda a especificar e testar invariantes. A latência de rede e a variabilidade do modelo impedem inferir garantias de tempo real dessa analogia.

## Resultados relatados

O questionário recebeu 100/100. No experimento complementar do Colab 01, Markdown apresentou 9/12 respostas estruturalmente válidas, com 2.133 tokens de entrada e 252 de saída. XML apresentou 10/12, com 2.181 de entrada e 258 de saída. Foram 24 chamadas e 4.824 tokens no total. Uma diferença de um caso válido em uma amostra pequena é insuficiente para concluir superioridade de um delimitador. Houve classificações sem respaldo que passaram pelas validações estrutural e referencial.

A responsável informou seis cenários offline aprovados e recuperação de erro em execução real no Colab 02. No Colab 03, informou três TODOs concluídos, seis cenários aprovados e uma execução real concluída. O desafio extra teve oito verificações aprovadas, incluindo seis de regressão. A suíte local usa respostas simuladas e o mapeamento integral para os enunciados originais permanece pendente. [Evidências experimentais](../experimentos.md) · [Registro do G02](../gates/G02.md)

## Observação da integração real

Uma execução autorizada reproduziu a sequência de quatro chamadas da simulação e registrou a conta de luz fictícia uma única vez. A entrada observada cresceu com o histórico e foi menor que a projeção em todas as chamadas. A amostra de um cenário ajuda a entender a diferença entre projeção preventiva e custo estimado observado, mas é insuficiente para recalibrar a heurística. [Resultados por chamada](../experimentos.md)
