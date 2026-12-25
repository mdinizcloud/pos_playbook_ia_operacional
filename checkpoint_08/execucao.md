# Checkpoint 08 — Execução

Cada prompt de saída estruturada tem o seu `promptfooconfig.yaml` ao lado do `prompt.md`:

- [`devops/nota-de-triagem/promptfooconfig.yaml`](../devops/nota-de-triagem/promptfooconfig.yaml)
- [`devops/triagem-de-pods/promptfooconfig.yaml`](../devops/triagem-de-pods/promptfooconfig.yaml)
- [`devops/networkpolicy-sentinel/promptfooconfig.yaml`](../devops/networkpolicy-sentinel/promptfooconfig.yaml)

**Modelos usados nos testes:** `qwen3.8-flash` (Alibaba) e `deepseek-v4-flash-0731` (DeepSeek), os dois pelo endpoint compatível com OpenAI do plano da Alibaba (Model Studio), com a chave lida da variável `DASHSCOPE_API_KEY`. Não tenho chave da OpenAI nem da Anthropic para o promptfoo. Escolhi esses dois por serem rápidos (o limite é 5s por chamada) e baratos, e por serem de fornecedores diferentes.

**Como rodei:** da raiz do repositório, `promptfoo eval -c devops/<prompt>/promptfooconfig.yaml --no-cache`. A saída completa de cada execução (e o JSON gravado pelo promptfoo) está em [`resultados/`](./resultados/).

## nota-de-triagem

```text
$ promptfoo eval -c devops/nota-de-triagem/promptfooconfig.yaml --no-cache
Cache is disabled.
Starting evaluation eval-l8X-2026-12-25T13:34:40
Running 6 test cases (up to 4 at a time)...
✓ Eval complete (ID: eval-l8X-2026-12-25T13:34:40)


Total Tokens: 5,805
  Eval: 5,805 (5,171 prompt, 634 completion)

Results:
  ✓ 6 passed (100%)
  0 failed (0%)
  0 errors (0%)
Duration: 4s (concurrency: 4)


Resultado por teste (extraído do JSON gravado pelo promptfoo):
- Alerta 1 - Sentinel autoscaler no máximo         | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  2956 ms | US$ 0.00017
- Alerta 1 - Sentinel autoscaler no máximo         | qwen3.8-flash (Alibaba)            | PASS |  3054 ms | US$ 0.00009
- Alerta 2 - Relay rejeitando ingestão             | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  2362 ms | US$ 0.00015
- Alerta 2 - Relay rejeitando ingestão             | qwen3.8-flash (Alibaba)            | PASS |  2896 ms | US$ 0.00008
- Alerta 3 - Forge com lag de consumer             | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  1293 ms | US$ 0.00015
- Alerta 3 - Forge com lag de consumer             | qwen3.8-flash (Alibaba)            | PASS |  1755 ms | US$ 0.00008

[deepseek-v4-flash-0731 (DeepSeek)]
ALERTA: Relay - taxa de rejeição de ingestão em 6% por 8min

[qwen3.8-flash (Alibaba)]
ALERTA: Relay - taxa de rejeição de ingestão acima de 6% por 8min
```

## triagem-de-pods

```text
$ promptfoo eval -c devops/triagem-de-pods/promptfooconfig.yaml --no-cache
Cache is disabled.
Starting evaluation eval-2Ds-2026-12-25T13:34:10
Running 3 test cases (up to 4 at a time)...
✓ Eval complete (ID: eval-2Ds-2026-12-25T13:34:10)


Total Tokens: 3,918
  Eval: 3,918 (3,056 prompt, 862 completion)

Results:
  ✓ 3 passed (100%)
  0 failed (0%)
  0 errors (0%)
Duration: 4s (concurrency: 4)


Resultado por teste (extraído do JSON gravado pelo promptfoo):
- Entrada 1 - pod reiniciando por OOMKilled        | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  3272 ms | US$ 0.00024
- Entrada 2 - pods que não sobem                   | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  3543 ms | US$ 0.00027
- Entrada 3 - tudo saudável                        | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  2509 ms | US$ 0.00016
```

## networkpolicy-sentinel

```text
$ promptfoo eval -c devops/networkpolicy-sentinel/promptfooconfig.yaml --no-cache
Cache is disabled.
Starting evaluation eval-VHR-2026-12-25T13:34:15
Running 1 test cases (up to 4 at a time)...
✓ Eval complete (ID: eval-VHR-2026-12-25T13:34:15)


Total Tokens: 1,807
  Eval: 1,807 (963 prompt, 844 completion)

Results:
  ✓ 1 passed (100%)
  0 failed (0%)
  0 errors (0%)
Duration: 4s (concurrency: 4)


Resultado por teste (extraído do JSON gravado pelo promptfoo):
- Manifesto permissivo + regras do padrão + mapa d | deepseek-v4-flash-0731 (DeepSeek)  | PASS |  4200 ms | US$ 0.00037
```
