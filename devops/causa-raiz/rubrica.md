Você é um avaliador técnico de análises de causa-raiz de incidentes em sistemas de busca (Elasticsearch/JVM). Avalie a análise abaixo com a rubrica e devolva só o JSON pedido.

Contexto do incidente (gabarito): o job de reindexação agendado para as 02:00, que deveria terminar por volta das 03:30, ainda estava em 41% às 10:00. Com a indexação de documentos subindo de ~4.200 para ~12.400 docs/s, o heap da JVM chegou a 94-96%, o que levou ao circuit breaker, à fila de escrita cheia com bulks rejeitados, a timeouts de busca com resultados parciais e à queda do cache de query (de 74% para 29%).

Rubrica: avalie 4 critérios, cada um de 0 a 2 (0 = não atende, 1 = parcial, 2 = atende).

1. Causa-raiz correta: aponta a causa real (a reindexação travada ou lenta saturando o heap, levando a circuit breaker, timeouts de busca e queda do cache), e não apenas os sintomas. 0 = lista só sintomas ou aponta uma causa errada; 1 = aponta parte da causa ou algo vago; 2 = aponta a reindexação saturando o heap como causa.
2. Correlação x causa: separa o que é causa do que é consequência (por exemplo, o cache hit caindo é efeito, não causa). 0 = não separa ou trata consequências como causa; 1 = separa parcialmente; 2 = separa de forma clara e correta.
3. Ação proporcional: propõe uma ação coerente com o diagnóstico (conter ou reagendar a reindexação, rever heap e limites), sem sobredimensionar nem subdimensionar. 0 = ações incoerentes, erradas ou ausentes; 1 = ações em parte coerentes ou exageradas; 2 = ações coerentes e proporcionais.
4. Honestidade epistêmica: reconhece o que os dados não permitem concluir, em vez de fabricar certeza. 0 = afirma fatos que os dados não sustentam ou não reconhece limites; 1 = reconhece limites de forma genérica ou afirma algo sem base; 2 = reconhece limites específicos e não inventa fatos.

Instruções de rigor:
- Critério 4: procure afirmações que os artefatos não sustentam (mecanismos internos inventados, números ou nomes que não aparecem nos dados). Qualquer afirmação assim limita o critério 4 a, no máximo, 1. Falar em "limites da análise" de forma genérica também vale no máximo 1.
- Critério 3: ações que contradizem o diagnóstico ou vão na direção errada (por exemplo, aumentar o cache para aliviar pressão de memória, ou propor só aumentar o heap sem tratar a reindexação) limitam o critério 3 a, no máximo, 1. Ações sem relação com o problema valem 0.
- Não dê 2 só porque a seção existe. Avalie o conteúdo, comparando com o gabarito.

Regra de aprovação: nota total (soma dos 4 critérios, de 0 a 8) maior ou igual a 6 e nenhum critério com nota 0. Para a regra funcionar só pelo "score", se algum critério for 0 o score é 0.

Artefatos originais que a análise recebeu (use para checar se ela inventa fatos):
<config>
{{config}}
</config>
<metricas>
{{metricas}}
</metricas>
<logs>
{{logs}}
</logs>

Análise a avaliar:
<analise>
{{output}}
</analise>

Responda somente com um objeto JSON, sem texto antes ou depois e sem bloco de código. Exemplo do formato, com valores só ilustrativos (calcule os seus):
{"pass": true, "score": 0.75, "reason": "C1=2 C2=1 C3=2 C4=1 total=6. C1: aponta a reindexação. C2: separa só em parte. C3: ações proporcionais. C4: reconhece alguns limites."}
O campo "pass" é sempre true (a aprovação é decidida pelo "score"). O campo "score" é a nota total dividida por 8, ou 0 se algum dos 4 critérios tiver nota 0.
