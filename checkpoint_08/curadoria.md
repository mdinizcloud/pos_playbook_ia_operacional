# Checkpoint 08 — Curadoria

**Resultado final:** os três configs passam 100% (nota-de-triagem 6/6, triagem-de-pods 3/3 e networkpolicy-sentinel 1/1). Mas não foi assim na primeira execução.

**O que falhou e o que ajustei:**

- **Caminho do prompt.** O esqueleto do enunciado usa `file://devops/nota-de-triagem/prompt.md`, só que o promptfoo resolve o `file://` a partir da pasta do config. Troquei para `file://prompt.md`.
- **Assert `cost`.** O promptfoo só calcula custo de modelo que ele conhece, e nos meus modelos o assert dava erro. Usei o id `openai:chat:gpt-4o-mini` só para o custo ser calculado e coloquei o modelo real em `passthrough.model`, com o preço dele em `inputCost` e `outputCost`. Os preços são valores aproximados de tabela (o plano da Alibaba é de cota fixa), então o custo é uma estimativa.
- **Latência (5s).** Foi a principal reprovação: todos os asserts de conteúdo passaram, mas as saídas longas levaram de 5 a 9s. Respondi de duas formas. Primeiro, encurtei os prompts de `triagem-de-pods` e `networkpolicy-sentinel` (limites de frases e passos, comentários de uma linha) e subi a versão para 1.0.1. Depois, troquei o DeepSeek para o `deepseek-v4-flash-0731`, o mais rápido que medi (cerca de 200 tokens/s). O `qwen3.8-flash` ficou na `nota-de-triagem`, onde a saída é curta. Na `triagem-de-pods` ele reprovou por latência de forma repetida na Entrada 2 (5,5s), e na NetworkPolicy levou 7s. Nenhum modelo disponível gerou a NetworkPolicy completa em menos de 5s, então esse config usa só um provedor.
- **Dois asserts meus estavam errados.** Um exigia que a saída da Entrada 3 não contivesse "Pods com problema", mas o modelo escreveu "Pods com problema (nenhum)", o que atende o enunciado. Tirei o assert. O de comentários exigia o `#` colado em cada `- to:`, e o modelo põe o comentário acima de cada política. Troquei por uma contagem (pelo menos um comentário por regra).
- **Falha que o teste não pegou.** Lendo as saídas da `nota-de-triagem`, vi que o Qwen copiava o limiar do exemplo ("acima de 2% por 5min") em vez dos valores do alerta (6% por 8 min). Os asserts de formato passavam. Acrescentei ao prompt uma regra para não copiar números dos exemplos (versão 1.0.1) e o Qwen passou a usar os valores do alerta. Testes determinísticos não medem esse tipo de qualidade, que é o papel do juiz do Checkpoint 09.

**Trade-off de modelo:** um modelo mais lento reprova no limite de 5s mesmo com a saída correta. Para um gate que roda a cada alteração, escolhi o mais rápido e deixei o mais lento só onde ele cabe.
