# Checkpoint 09 — Curadoria

**Como calibrei o juiz:** pontuei sozinho 5 saídas (de Claude, DeepSeek, Qwen e dois modelos locais de 3B) lendo cada uma contra os 4 critérios, e comparei com a nota do juiz critério a critério. Usei modelos de qualidade diferente de propósito, para ter saídas boas, medianas e ruins.

**O que ajustei, rodada a rodada:**

- **Rodada 0, juiz `glm-5.2`:** não serviu. Em 3 das 5 saídas ele não devolveu JSON que o promptfoo conseguisse ler e em uma copiou o modelo de resposta ("C1=n"). Troquei para o `qwen3.8-max`, sem modo de raciocínio, e coloquei no prompt um exemplo de resposta com números.
- **Rodada 1, `qwen3.8-max`:** ficou a no máximo 1 ponto da minha nota e concordou nas 5 decisões, mas era mais generoso do que eu: deu 2 em tudo na saída do DeepSeek, que inventa um mecanismo ("dataframes de docs") que os dados não sustentam. Acrescentei regras de rigor: afirmação sem base nos artefatos limita o critério 4 a 1, e ação na direção errada (por exemplo, aumentar o cache para aliviar pressão de memória) limita o critério 3 a 1.
- **Rodada 2:** o juiz passou a rebaixar, mas errou de duas formas. Acusou a saída do DeepSeek de inventar `cerebro-node-3` e "cache de 512MB", que estão nos artefatos, porque ele só via a análise e não os dados. E devolveu `pass: false` com nota total 6, contra a regra. Dei ao juiz os três artefatos originais e passei a aprovação a depender só do `score` (o juiz marca `pass: true` sempre e o score vira 0 se algum critério for 0).
- **Rodada 3:** o juiz passou a apontar os problemas certos (por exemplo, o "dataframes" inventado) e as notas ficaram a no máximo 1 ponto das minhas em todos os critérios, com as mesmas decisões de aprovação.

**Limites que ficaram:** o juiz ainda diverge de mim em 3 dos 20 pontos (em todos, por 1 ponto): foi mais generoso do que eu em dois (critérios 4 e 2) e mais duro em um (critério 4). O `qwen3.8-max` é do mesmo fornecedor do `qwen3.8-flash` que também avaliei, o que pode favorecer essa saída. A calibração usa 5 amostras, que é pouco, e a minha nota também é uma opinião, não uma verdade absoluta.

**Um erro que não era do prompt:** na primeira execução do gate real, a nota deu 0 no critério 3, porque o provider do promptfoo corta a resposta em 1024 tokens por padrão e a análise saiu sem a seção de ações. O juiz estava certo em zerar. Subi o `max_tokens` para 4096 e o gate passou nas três execuções seguintes (notas 1,0, 1,0 e 0,875).

**Custo e contexto:** cada execução do gate usa cerca de 11 mil tokens (5 mil para gerar e 6 mil para o juiz, que recebe a rubrica e os três artefatos), e leva uns 18 s. Este config não tem os asserts de latência e custo do Checkpoint 08, porque a análise tem mais de 1.000 palavras e não cabe em 5 s.
