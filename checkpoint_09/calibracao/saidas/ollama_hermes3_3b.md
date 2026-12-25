## Causa-raiz
The root cause can be summarized as follows:
- High memory usage in Elasticsearch, specifically in index hierarchy and indexing memory controller, leading to heap overflow and data too large errors. This started around 09:00 UTC and persisted until the system was manually shutdown around 10:05 UTC.

**Evidence**:
- High heap usage (`heap_used_pct > 90%`) around 09:30 UTC (2026-05-13T09:30 UTC).
- Circuit breaker tripped due to heap overflow (`usage [7.7gb/8gb] (96%) over limit`) around 09:58:47 UTC (2026-05-13T09:58:47,001).
- Data too large error when searching in the affected shard `logs-2026.05[7]` around 10:03:39 UTC (2026-05-13T10:03:50,640).

## Linha do tempo
Reconstruction of the degradation timeline:

- 2026-05-13T08:02:11 UTC: Reindex task created [3.8M]/[10M] docs
- 2026-05-13T08:14:33 UTC: Warning about high garbage collection time
- 2026-05-13T08:41:07 UTC: Indexing buffer above limit and throttling indexing for shard [logs-2026.05][7]
- 2026-05-13T09:03:55 UTC: Write thread pool queue at [150/200]
- 2026-05-13T09:12:48 UTC: Additional warning about high garbage collection
- 2026-05-13T09:20:02 UTC: Reindex task created [4.0M]/[10M] docs
- 2026-05-13T09:31:17 UTC: Circuit breaker usage [6.9gb/8gb] (86%) approaching limit
- 2026-05-13T09:44:29 UTC: Slow query on shard [logs-2026.05][7] took [2380ms]
- 2026-05-13T09:51:08 UTC: Additional warning about write thread pool queue
- 2026-05-13T09:58:43 UTC: Write thread pool queue full and bulk requests rejected
- 2026-05-13T09:58:46 UTC: Indexing buffer above limit, throttling shard [logs-2026.05][7], query cache hit ratio dropped to 29%
- 2026-05-13T09:58:47 UTC: Circuit breaker tripped due to heap overflow
- 2026-05-13T09:58:50 UTC: Data too large error when searching in the affected shard `logs-2026.05[7]`

## Cadeia causal
1. High garbage collection time during the reindex task, causing index buffer above limit and throttling indexing around 2026-05-13T08:41:07 UTC.
2. Indexing buffer above limit and throttling indexing for shard `logs-2026.05[7]` causing slow queries and circuit breaker tripping around 09:44:29 UTC.
3. High heap usage and heap overflow leading to data too large errors and circuit breaker tripping around 09:58:47 UTC.
4. Data too large error when searching in the affected shard `logs-2026.05[7]` causing degradation of search capabilities around 10:03:39 UTC.

## Causa x consequência
| Sintoma | Tipo | Justificativa |
| --- | --- | --- |
| High garbage collection time causing indexing buffer above limit | Consequência | High garbage collection time during the reindex task caused index buffer above limit and throttling indexing for shard `logs-2026.05[7]`. |
| Indexing buffer above limit and throttling indexing causing slow queries and circuit breaker tripping | Consequência | Indexing buffer above limit and throttling indexing for shard `logs-2026.05[7]` caused slow queries and circuit breaker tripping. |
| High heap usage and heap overflow causing data too large errors and circuit breaker tripping | Consequência | High heap usage and heap overflow caused data too large errors and circuit breaker tripping. |
| Data too large error when searching in the affected shard causing degradation of search capabilities | Consequência | Data too large error when searching in the affected shard `logs-2026.05[7]` caused degradation of search capabilities. |

## O que os dados não permitem concluir
The logs and metrics do not allow us to:
- Determine the specific amount of heap memory that would have prevented the degradation
- Identify the root cause of the garbage collection spikes

Additional data such as heap memory allocation statistics and heap usage trends would be helpful.

## Ação recomendada
### Contenção imediata
- Increase the `refresh_interval` to e.g., 5s. This would ensure that changes are made available more quickly.
- Increase the `jvm_heap` to e.g., 12g to ensure that there is enough heap memory for Elasticsearch to operate properly.

### Correção de médio prazo
- Reindex or refresh the affected index to ensure that the data is in a more consistent state.
- Analyze and optimize the queries to ensure that they are not causing high search times and memory usage.
