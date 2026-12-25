# Checkpoint 02 — Execução

**Modelo:** Gemini (gemini-helium-medium, via Antigravity CLI)

**Por que esse modelo:** a saída é curta e estruturada, então não precisa de um modelo grande, e a latência e o custo importam para uma nota feita a cada alerta. Também quis usar um provedor diferente do Checkpoint 01 (Google, em vez de Anthropic).

**Parâmetro:** `alerta_cru`, com os três alertas do enunciado.

## Entrada 1

<details>
<summary>Alerta cru usado como parâmetro</summary>

```text
2026-05-12 14:02:09 UTC [Sentinel] autoscaler hit max replicas (60/60) on sentinel-api,
queue depth on Relay growing 2k/min, CPU avg 88%, tenant stark-industries
sending 4x baseline volume after onboarding new region
```

</details>

**Output:**

```text
ALERTA: Sentinel - autoscaler no limite (60/60 replicas) em sentinel-api, CPU avg 88% e fila do Relay crescendo 2k/min
IMPACTO: capacidade do sentinel-api saturada com acúmulo crescente na fila do Relay
HIPÓTESE INICIAL: volume 4x acima do baseline do tenant stark-industries após onboarding de nova região
AÇÃO IMEDIATA: avaliar aumento do limite de replicas do sentinel-api e acompanhar a fila do Relay
ESCALAR PARA: @sentinel-core se a fila do Relay ou a CPU não estabilizar em 15min
```

## Entrada 2

<details>
<summary>Alerta cru usado como parâmetro</summary>

```text
2026-05-13 03:11:00 UTC [Relay] ingest reject rate 6% for 8min, tenant wakanda-systems,
buffer saturated after deploy 02:55
```

</details>

**Output:**

```text
ALERTA: Relay - taxa de rejeição de ingestão em 6% por 8min
IMPACTO: ingestão degradada para o tenant wakanda-systems por saturação do buffer
HIPÓTESE INICIAL: deploy às 02:55 saturou o buffer de ingestão
AÇÃO IMEDIATA: avaliar rollback do deploy das 02:55 e acompanhar a taxa de rejeição
ESCALAR PARA: @relay-core se a rejeição não cair em 10min
```

## Entrada 3

<details>
<summary>Alerta cru usado como parâmetro</summary>

```text
2026-05-13 11:40:22 UTC [Forge] consumer lag 9min and climbing, batch forge-batch-ingest
delayed after previous job failure, downstream Sentinel starting to lag
```

</details>

**Output:**

```text
ALERTA: Forge - consumer lag em 9min e subindo
IMPACTO: downstream Sentinel começando a apresentar lag
HIPÓTESE INICIAL: atraso do batch forge-batch-ingest após falha no job anterior
AÇÃO IMEDIATA: investigar a falha do job anterior de forge-batch-ingest e acompanhar o consumer lag
ESCALAR PARA: @data-platform se o lag não estabilizar em 20min
```
