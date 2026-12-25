# Checkpoint 03 — Execução

**Modelo:** Claude Sonnet

**Por que esse modelo:** a análise cruza três artefatos e precisa separar causa de consequência e admitir o que não dá para concluir, que é o tipo de raciocínio em que o Sonnet vai bem. A latência não é crítica. Os dados são fictícios; o que eu sanitizaria num caso real está na curadoria.

**Parâmetros:** `config`, `metricas` e `logs`, com os artefatos do enunciado.

<details>
<summary>config (Artefato 1)</summary>

```yaml
# cerebro.yaml — configuração do cluster Elasticsearch (repositório de infra)
cerebro:
  shards: 12
  replicas_per_shard: 1
  jvm_heap: 8g
  refresh_interval: 1s
  reindex_job:
    schedule: "0 2 * * *"     # roda todo dia às 02:00
    avg_duration_min: 90      # normalmente termina ~03:30
  query_cache:
    enabled: true
    size_mb: 512
```

</details>

<details>
<summary>metricas (Artefato 2)</summary>

```text
| timestamp | search_p99_ms | indexed_docs_per_s | heap_used_pct | cache_hit_pct |
| --- | ---: | ---: | ---: | ---: |
| `2026-05-13 08:00 UTC` | 850 | 4200 | 61 | 74 |
| `2026-05-13 08:30 UTC` | 1100 | 4100 | 68 | 71 |
| `2026-05-13 09:00 UTC` | 2300 | 9800 | 79 | 58 |
| `2026-05-13 09:30 UTC` | 4100 | 11200 | 88 | 41 |
| `2026-05-13 10:00 UTC` | 6700 | 12400 | 94 | 29 |
```

</details>

<details>
<summary>logs (Artefato 3)</summary>

```text
[2026-05-13T08:02:11,540][INFO ][o.e.t.LoggingTaskListener              ][cerebro-node-3] reindex task [88123] (scheduled 02:00) progress, created [3.8M]/[10M] docs (38%)
[2026-05-13T08:14:33,019][WARN ][o.e.m.j.JvmGcMonitorService            ][cerebro-node-3] [gc][young] duration [620ms], collections [1] in [10s], heap [4.9gb]->[3.1gb]/[8gb]
[2026-05-13T08:41:07,222][INFO ][o.e.i.IndexingMemoryController         ][cerebro-node-3] now throttling indexing for shard [logs-2026.05][7]: segment writing can't keep up
[2026-05-13T09:03:55,810][WARN ][o.e.t.ThreadPool                       ][cerebro-node-3] write thread pool queue at [150/200]
[2026-05-13T09:12:48,402][WARN ][o.e.m.j.JvmGcMonitorService            ][cerebro-node-3] [gc][old] duration [1.1s], collections [2] in [60s], heap [6.3gb]->[5.9gb]/[8gb]
[2026-05-13T09:20:02,118][INFO ][o.e.t.LoggingTaskListener              ][cerebro-node-3] reindex task [88123] (scheduled 02:00) progress, created [4.0M]/[10M] docs (40%)
[2026-05-13T09:31:17,653][WARN ][o.e.i.b.HierarchyCircuitBreakerService ][cerebro-node-3] [parent] usage [6.9gb/8gb] (86%), approaching limit
[2026-05-13T09:44:29,901][WARN ][o.e.s.SearchService                    ][cerebro-node-3] slow query on shard [logs-2026.05][7] took [2380ms]
[2026-05-13T09:51:08,377][WARN ][o.e.t.ThreadPool                       ][cerebro-node-3] write thread pool queue at [188/200]
[2026-05-13T09:58:41,102][WARN ][o.e.t.ThreadPool                       ][cerebro-node-3] write thread pool queue full [200/200], rejecting bulk — EsRejectedExecutionException
[2026-05-13T09:58:43,210][WARN ][o.e.m.j.JvmGcMonitorService            ][cerebro-node-3] [gc][old] duration [1.8s], collections [4] in [60s], heap [7.6gb]->[7.4gb]/[8gb]
[2026-05-13T09:58:44,005][INFO ][o.e.t.LoggingTaskListener              ][cerebro-node-3] reindex task [88123] (scheduled 02:00) still running, created [4.1M]/[10M] docs (41%), ETA unknown
[2026-05-13T09:58:45,889][WARN ][o.e.i.IndexingMemoryController         ][cerebro-node-3] indexing buffer above limit, throttling shard [logs-2026.05][7]
[2026-05-13T09:58:46,330][DEBUG][o.e.s.query.QueryPhase                 ][cerebro-node-3] shard [logs-2026.05][7] search took [5031ms] (timeout [5000ms])
[2026-05-13T09:58:46,512][ERROR][o.e.s.SearchService                    ][cerebro-node-3] search returned partial results: 11/12 shards succeeded
[2026-05-13T09:58:46,701][WARN ][o.e.i.b.HierarchyCircuitBreakerService ][cerebro-node-3] [parent] circuit breaker tripped, usage [7.7gb/8gb] (96%) over limit
[2026-05-13T09:58:47,001][WARN ][o.e.i.cache.query.IndicesQueryCache    ][cerebro-node-3] query cache eviction rate spiking, hit_ratio dropped to 0.29
[2026-05-13T10:01:12,778][ERROR][o.e.s.SearchService                    ][cerebro-node-3] CircuitBreakingException: [parent] Data too large, would be [7.9gb/8gb]
[2026-05-13T10:03:39,255][WARN ][o.e.t.ThreadPool                       ][cerebro-node-3] write thread pool rejected [1284] bulk requests in last 5min
[2026-05-13T10:05:50,640][ERROR][o.e.s.SearchService                    ][cerebro-node-3] all shards failed for index [logs-2026.05] on 3 of last 20 queries
```

</details>

**Output:**

## Causa-raiz
O reindex agendado para 02:00 (task 88123) não terminou no prazo normal (~03:30) e ainda estava rodando às 09:58 (41%). Ele disputa heap, I/O e threads de escrita com o tráfego normal. Por volta das 09:00 a carga de indexação mais que dobrou (4.200 → 9.800 docs/s), o heap passou de 79% e o nó entrou em pressão de memória, que degradou a busca e levou ao circuit breaker. O vínculo entre o reindex e o pico de indexação é a hipótese mais provável, não um fato provado (ver limites).

## Linha do tempo
- **02:00**: início programado do reindex (config: `schedule`, `avg_duration_min: 90`). O término esperado era ~03:30.
- **08:00**: baseline com p99 850 ms, 4.200 docs/s, heap 61%, cache hit 74%.
- **08:02**: reindex em 38% (3,8M/10M), cerca de 6 h depois do início.
- **08:14**: GC young de 620 ms, heap 4,9→3,1 GB.
- **08:30**: p99 1.100 ms, heap 68%, cache 71%. A degradação começa de forma leve.
- **08:41**: throttling de indexação no shard `logs-2026.05[7]` ("segment writing can't keep up").
- **09:00**: p99 2.300 ms, indexação 9.800 docs/s, heap 79%, cache 58%. Fila de escrita em 150/200 às 09:03.
- **09:12**: GC old de 1,1 s, heap 6,3→5,9 GB.
- **09:20**: reindex em 40% (4,0M). Foram só ~0,2M docs em ~1 h20.
- **09:30**: p99 4.100 ms, heap 88%, cache 41%. Breaker parent em 86% às 09:31.
- **09:44**: query lenta de 2.380 ms no shard 7.
- **09:51–09:58**: fila de escrita 188/200 e depois 200/200, com `EsRejectedExecutionException`. GC old de 1,8 s com quase nada liberado (7,6→7,4 GB).
- **09:58**: busca no shard 7 estoura o timeout (5.031 ms) e retorna resultado parcial (11/12 shards). O breaker dispara em 96% e o hit ratio do cache cai para 0,29.
- **10:00**: p99 6.700 ms, heap 94%, indexação 12.400 docs/s, cache 29%.
- **10:01–10:05**: `CircuitBreakingException`, 1.284 bulks rejeitados em 5 min, e "all shards failed" em 3 de 20 queries.

## Cadeia causal
1. O reindex excede em muito a janela esperada: 38% após 6 h contra ~90 min previstos (`avg_duration_min: 90`, log das 08:02). Ele segue sem ETA às 09:58.
2. O progresso quase estagnou entre 08:02 e 09:58 (38% → 41%), enquanto o nó gasta recursos. Isso indica que o reindex está lento ou travado, não apenas longo (logs de progresso).
3. A pressão de escrita e segmentos aparece primeiro como throttling no shard 7 (08:41) e GC young de 620 ms (08:14), antes da explosão de latência.
4. A indexação sobe de 4.200 para 9.800 e 12.400 docs/s (métricas 09:00–10:00) e a fila de escrita enche (150 → 188 → 200/200). Com `refresh_interval: 1s`, cada refresh gera segmentos pequenos, o que aumenta merges e uso de heap.
5. O heap sobe de 61% para 94% e o GC old libera cada vez menos (6,3→5,9; 7,6→7,4 GB), sinal de heap retido e não de lixo coletável (logs de GC, `jvm_heap: 8g`).
6. O parent circuit breaker se aproxima do limite (86% às 09:31) e depois dispara (96% às 09:58; exceção às 10:01).
7. A pressão de memória e o GC pausam o nó e reduzem o espaço útil do cache. O hit ratio cai de 74% para 29%, e mais buscas vão ao disco (`query_cache` 512 MB, log do cache às 09:58).
8. A latência de busca sobe de 850 ms para 6.700 ms. Queries estouram o timeout de 5 s no shard 7, voltam resultados parciais e, por fim, falham por completo (logs das 09:58 e 10:05). Esse é o sintoma que o usuário sente.

## Causa x consequência
| Sintoma | Tipo | Justificativa |
| --- | --- | --- |
| Reindex 88123 ainda rodando e lento | Causa (raiz provável) | É o primeiro evento anômalo: devia ter terminado às ~03:30 e continua às 09:58. Mecanismo: reindex em massa consome heap, I/O e threads de escrita. |
| Aumento de indexação (4.200 → 12.400 docs/s) | Causa intermediária | Precede o pico de latência (09:00) e alimenta a fila de escrita e o heap. A origem do volume extra (reindex, tráfego novo ou retries) não está provada. |
| Throttling de indexação no shard 7 | Consequência inicial / amplificador | Aparece às 08:41, antes da fila de escrita encher. Mostra que o shard não acompanha a escrita e retém buffers. |
| Fila de escrita cheia e bulks rejeitados | Consequência | Surge depois do aumento de indexação e do throttling. É backpressure, não origem do problema. |
| Heap alto e GC old longo | Consequência que vira causa | Resulta da carga de escrita e merges, mas depois piora a busca por pausas. Vira o mecanismo central da degradação. |
| Circuit breaker | Consequência | É proteção do nó que dispara por heap alto. Gera as falhas de busca, mas não as origina. |
| Queda do cache hit (74% → 29%) | Consequência | A queda acompanha a subida do heap e vem depois da pressão de memória. Evicção por pressão é plausível, mas não está confirmada. |
| Latência p99 alta, resultados parciais, shards falhando | Consequência (sintoma ao usuário) | Fim da cadeia: GC, cache frio e breaker atingem as queries, especialmente no shard 7. |

## O que os dados não permitem concluir
- **Se o reindex causou o pico de 9.800–12.400 docs/s.** O reindex avançou só ~0,2M docs em ~1 h20, o que não explica sozinho essa taxa. Pode haver tráfego de ingestão novo ou retries de bulk rejeitado. Para diferenciar: taxa de indexação por origem (reindex vs. bulk de aplicação) e `_tasks` com `docs/s` do reindex.
- **Por que o reindex está lento ou travado.** Faltam o início real da execução, o status (`_tasks/88123`) e logs entre 02:00 e 08:00. Também não se sabe se houve reinício ou se a execução de hoje é a mesma de ontem sobreposta.
- **Se o problema está concentrado no shard 7.** Os logs citam `logs-2026.05[7]` repetidamente, mas não há métricas por shard para descartar hot shard ou mapeamento pesado.
- **Se o heap é pressão de indexação ou de busca.** Seria preciso o breakdown de memória (segments, fielddata, query cache, indexing buffer) via `_nodes/stats`.
- **Todos os logs são do `cerebro-node-3`.** Não sabemos se os demais nós têm o mesmo quadro.
- **O que aconteceu entre 02:00 e 08:00.** As métricas começam às 08:00, então não há como ver quando a degradação realmente começou.

## Ação recomendada

### Contenção imediata
1. **Pausar ou cancelar o reindex 88123** (`_tasks/88123/_cancel`, após confirmar o estado). Efeito esperado: reduz a carga de escrita e permite ao heap cair. Se for um reindex longo e valioso, avaliar `_rethrottle` com valor baixo antes de cancelar.
2. **Aguardar o alívio de heap e da fila de escrita** e monitorar `heap_used_pct`, `write queue` e o breaker. Efeito: o breaker deixa de disparar e as buscas voltam à faixa do baseline (~850 ms) se a hipótese estiver certa.
3. **Aumentar temporariamente o `refresh_interval`** do índice afetado (ex.: 30s) enquanto durar a recuperação. Efeito: menos segmentos pequenos, menos merge e menos heap, ao custo de visibilidade mais lenta dos documentos.
4. **Se o heap não cair após o cancelamento**, reiniciar ou reciclar apenas o nó afetado, depois de verificar o estado das réplicas. Efeito: limpa o heap retido, mas é paliativo se a causa voltar.
5. **Comunicar degradação com resultados parciais** a quem consome a busca, já que há respostas com 11/12 shards.

### Correção de médio prazo
1. **Tornar o reindex seguro**: janela com timeout, alerta se passar de `avg_duration_min` (ex.: 2×), trava contra execução sobreposta e `requests_per_second` limitado. Efeito: evita que um job noturno invada o horário de pico sem ninguém notar.
2. **Reindexar com `refresh_interval: -1` ou valor alto e réplicas em 0** no índice de destino, restaurando ao final. Efeito: menos custo por documento.
3. **Investigar o shard 7** (tamanho, mapeamento, distribuição de documentos) e rebalancear ou dividir se for hot shard.
4. **Alertas em sinais precoces**: GC old, fila de escrita acima de ~50% e breaker acima de ~75%, em vez de alertar só na latência. Efeito: o aviso teria saído por volta das 08:14–08:41, cerca de 1h30 antes dos rejeições.
5. **Rever dimensionamento** só depois de entender o consumo de heap: `jvm_heap: 8g` pode ser pequeno para a carga, mas aumentar sem diagnosticar apenas adia o problema.
