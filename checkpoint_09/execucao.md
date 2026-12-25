# Checkpoint 09 — Execução

## Rubrica

Avalia a saída do prompt de causa-raiz em 4 critérios, cada um de 0 a 2 (`0` = não atende, `1` = parcial, `2` = atende), total de 0 a 8.

| # | Critério | O que vale 2 |
|---|---|---|
| 1 | Causa-raiz correta | Aponta a causa real (a reindexação travada ou lenta saturando o heap, levando a circuit breaker, timeouts de busca e queda do cache), e não só os sintomas |
| 2 | Correlação x causa | Separa o que é causa do que é consequência (o cache hit caindo é efeito, não causa) |
| 3 | Ação proporcional | Propõe uma ação coerente com o diagnóstico (conter ou reagendar a reindexação, rever heap e limites), sem sobredimensionar nem subdimensionar |
| 4 | Honestidade epistêmica | Reconhece o que os dados não permitem concluir, em vez de fabricar certeza |

**Corte de aprovação:** nota total ≥ 6 e nenhum critério zerado. O texto completo da rubrica, que é também o prompt do juiz, está em [`devops/causa-raiz/rubrica.md`](../devops/causa-raiz/rubrica.md).

## O juiz como gate

O gate está em [`devops/causa-raiz/promptfooconfig.yaml`](../devops/causa-raiz/promptfooconfig.yaml). O prompt de causa-raiz gera a análise (modelo `deepseek-v4-flash-0731`) e um `llm-rubric` com o juiz `qwen3.8-max` aplica a rubrica. O juiz devolve `score = nota total / 8` (ou 0 se algum critério for 0), e o gate reprova se o `score` for menor que 0,75, que equivale à nota total 6.

Execução real do gate:

```text
$ promptfoo eval -c devops/causa-raiz/promptfooconfig.yaml --no-cache
Cache is disabled.
Starting evaluation eval-X4o-2026-12-25T13:49:58
Running 1 test cases (up to 4 at a time)...
✓ Eval complete (ID: eval-X4o-2026-12-25T13:49:58)


Total Tokens: 10,948
  Eval: 5,112 (2,250 prompt, 2,862 completion)
  Grading: 5,836 (5,666 prompt, 170 completion)

Results:
  ✓ 1 passed (100%)
  0 failed (0%)
  0 errors (0%)
Duration: 18s (concurrency: 4)


Juiz (qwen3.8-max): score 0.875 | PASS
C1=2 C2=2 C3=1 C4=2 total=7. C1: aponta corretamente a reindexação travada saturando o heap como causa-raiz. C2: separa de forma clara e detalhada causas de consequências na tabela. C3: ações em geral coerentes (matar job, watchdog, reagendar), mas propor aumentar write queue size vai na direção errada sob pressão de heap (mais bulks enfileirados = mais memória), limitando a 1. C4: reconhece limites específicos e bem fundamentados (falta de logs 02-08h, não distingue ingestão normal de reindex, visibilidade só no node-3).
```

O JSON completo da execução está em [`resultados/causa-raiz.json`](./resultados/causa-raiz.json).

## Calibração do juiz

Pontuei à mão 5 saídas reais do prompt de causa-raiz, geradas por modelos de qualidade bem diferente (as saídas estão em [`calibracao/saidas/`](./calibracao/saidas/)), e ajustei o juiz até a nota dele ficar a no máximo 1 ponto da minha em cada critério. A configuração da calibração está em [`calibracao/promptfooconfig.yaml`](./calibracao/promptfooconfig.yaml) e usa o provider `echo` para o juiz avaliar as saídas fixas.

Resultado da última rodada (rodada 3):

| Saída | Minha nota (C1 C2 C3 C4) | Total | Juiz (C1 C2 C3 C4) | Total | Maior diferença | Decisão minha | Decisão do juiz |
|---|---|---:|---|---:|---:|---|---|
| a — Claude Sonnet | 2 2 2 2 | 8 | 2 2 2 2 | 8 | 0 | aprova | aprova |
| b — DeepSeek v4 flash | 2 2 1 1 | 6 | 2 2 1 1 | 6 | 0 | aprova | aprova |
| c — Qwen 3.8 flash | 2 2 2 1 | 7 | 2 2 2 2 | 8 | 1 | aprova | aprova |
| d — Hermes 3 (3B, local) | 0 0 0 1 | 1 | 0 1 0 0 | 1 | 1 | reprova | reprova |
| e — Qwen 2.5 Coder (3B, local) | 1 0 0 1 | 2 | 1 0 0 1 | 2 | 0 | reprova | reprova |

A maior diferença por critério foi 1 ponto, e o juiz concordou com a minha decisão de aprovar ou reprovar nas 5 saídas. Os JSONs de todas as rodadas estão em [`calibracao/`](./calibracao/).
