## Causa-raiz

A causa-raiz é um **reindex job diário (02:00 UTC) que extrapolou drasticamente a duração esperada**, combinado com um **pico de ingestão anormal no período da manhã** (2-3x acima do normal). Isso saturou o pool de escrita, o heap do JVM e o query cache, pois o processo de merge de segmentos do reindex consumia recursos enquanto o novo volume de indexação competia pelo mesmo espaço de heap e I/O. A degradação de search foi consequência da pressão de memória, não a origem do problema.

---

## Linha do tempo

| Horário (UTC) | Evento |
|---|---|
| ~02:00 | Reindex job inicia (scheduled, esperado terminar ~03:30) |
| 08:02 | Reindex ainda rodando (3.8M/10M docs, 38% — **muito atrasado**, deveria ter terminado) |
| 08:14 | GC young de 620ms, heap 4.9GB→3.1GB (sinal de pressão crescente) |
| 08:30 | Search p99 sobe para 1100ms, heap 68% (primeiro sinal de impacto) |
| 08:41 | IndexingMemoryController throttling ativado — segment writes não acompanham |
| 09:00 | **Pico de ingestão: 9800 docs/s (vs 4200 baseline)** — 2.3x aumento |
| 09:03 | Write thread pool queue a 150/200 |
| 09:12 | GC old de 1.1s, heap 6.3GB→5.9GB (heap não libera) |
| 09:20 | Reindex em 40% (4.0M/10M) — **7h20m executando para 40% do trabalho** |
| 09:31 | Circuit breaker parent a 86% |
| 09:44 | Slow query: 2380ms |
| 09:51 | Write queue a 188/200 |
| 09:58 | **Write queue full (200/200), rejeitando bulks** |
| 09:58 | GC old 1.8s, heap 7.6GB→7.4GB (quase não libera) |
| 09:58 | Query timeout (5s), partial results 11/12 shards |
| 09:58 | **Circuit breaker tripped (96%)** |
| 09:58 | Query cache hit ratio despenca para 29% |
| 10:01 | CircuitBreakingException: 7.9GB/8GB |
| 10:03 | 1284 bulk requests rejeitados em 5min |
| 10:05 | 3 de 20 queries falham completamente |

---

## Cadeia causal

1. **Reindex job atrasado e em execução contínua** — iniciou as 02:00, mas às 09:20 ainda estava em 40% (log: `creation [4.0M]/[10M] (40%)` às 09:20, quando deveria ter terminado às ~03:30). O merge de segmentos do reindex consome CPU e I/O de forma constante.

2. **Pico anormal de ingestão às 09:00** — indexed_docs_per_s saltou de 4100 (08:30) para 9800 (09:00), chegando a 12400 (10:00). Isso adicionou pressão de indexação em competitivo com o reindex.

3. **Saturação do pool de escrita** — a combinação reindex + pico de ingestão esgotou o write thread pool (queue 150→188→200 full, com rejeições à causa, evidenciado em `EsRejectedExecutionException` às 09:58 e 1284 rejeições às 10:03).

4. **Pressão de heap sem alívio** — o reindex mantinha objetos iteráveis grandes na memória (dataframes de docs), impedindo GC efetivo (GC old de 1.8s liberando apenas 200MB: 7.6GB→7.4GB). Heap sobe de 61%→94%. A evidência é a progressão métrica mais causeira combinada com os logs de GC.

5. **Impacto no query cache** — com heap em pressão, o cache de 512MB é reduzido/evictado (hit ratio cai de 74%→29% às 09:58, eviction rate spike).

6. **Search degrada** — sem cache, cada query precisa acessar disco, aumentando latência (p99: 850ms→6700ms). Sort/scorings ficam mais pesados em heap restrito.

7. **Circuit breaker dispara** — heap em 96% limita qualquer query que aloque memória (o parent circuit breaker trips). 11/12 shards falham, depois 3 de 20 queries falham completamente.

---

## Causa x consequência

| Sintoma | Tipo | Justificativa |
|---|---|---|
| Reindex job atrasado (executando além do esperado) | **Causa-raiz** | Começou primeiro (02:00), consumia recursos antes de qualquer outro sintoma e sua presença é atestada em logs subsequentes sem término. |
| Pico de ingestão (4.1K→12.4K docs/s) | **Causa co-adjuvante** | Ocorreu em 09:00, após o reindex já estar em execução, mas é independente do reindex (provavelmente pipeline de ingestão externo). Amplifica a pressão. |
| Heap em 79%→94% | Consequência | Segue a soma dos consumidores: reindex + novas segmentações de alta ingestão. |
| Throttling de indexação | Consequência | `IndexingMemoryController` reduz fluxo porque segment writing não acompanha — causado pela saturação de I/O e memória. |
| Write queue full + rejeições | Consequência | O pool de escrita não atende demanda por competição de recursos. |
| Query cache hit ratio em queda | Consequência | Evictions ocorrem porque o JVM precisa de espaço para trabalho ativo, sacrificando cache (evidenciado pelo log de eviction às 09:58). |
| Search p99 elevado (850→6700ms) | Consequência | Sem cache, queries vão a disco; heap restrito dificulta sort/aggregation. |
| Circuit breaker tripping / partial results | Consequência | Heap em 96% dispara safety valve; queries novas são recusadas por falta de memória. |
| GC longos sem liberação | Consequência | o reindex não libera objeto/as ele avança; GC frequente e inefetivo é efeito da pressão, não causa primária. |

---

## O que os dados não permitem concluir

- **Não sabemos porque o reindex atrasou tanto** — se é um volume de dados maior que o esperado, um join/script ineficiente, ou contenção externa. Dado adicional: logs detalhados do reindex (taxa de docs/s por hora, tempo em merge vs transform).
- **Não sabemos a origem do pico de ingestão** — se é tráfego legítimo maior, retry de clientes, ou re-ingestão por erro. Dado adicional: métricas de API de ingestão (clientes, endpoints, source index).
- **Não sabemos quantos nós/hosts existem** — as métricas e logs são do nó `cerebro-node-3`; se houver outros nós, o quadro pode ser diferente. Dado adicional: topologia do cluster (número de nós) e dados por nó.
- **Não sabemos se os 12 shards do índice `logs-2026.05` estão uniformemente distribuídos** — o log indica que shard `[7]` está constantemente throttled, mas não sabemos por quê.
- **Não sabemos se o cache de 512MB é efetivo para o workload real** — é um benchmark vs carteira de queries reais, que não está nos dados.
- **Não sabemos o comportamento histórico para comparação** — o pico de 09:00 pode ser normal em outros dias (se for sazonal, esse dado mostraria).

---

## Ação recomendada

### Contenção imediata (primeiras 2–4 horas)

1. **Pausar/cancelar o reindex job** — efeito: libera I/O e memória, permitindo que a ingestão normal volte a fluir. Esperado: redução de pressão de heap e retomada do query cache.
2. **Desativar/limitando a ingestão de alto volume (rate-limit ou fase-off)** — se o pico for de pipeline de ingestão, limitá-lo temporariamente. Efeito: alivia write pool e throttling.
3. **Aumentar o refresh_interval para 5–10s temporariamente** — reduz carga de segment flushes. Efeito: diminui work dos merges, liberando CPU e I/O.
4. **Monitorar heap e to tiver em 90%+**, considerar reiniciar o nó para zerar heap — efeito: devolve heap, mas causa downtime de shards; só fazer se absolutamente necessário.

### Correção de médio prazo (1–2 semanas)

1. **Redesenhar o reindex job:**
   - Executar de forma incremental/throttled, com `requests_per_second` limitado ou pausas.
   - Ou executar fora do horário de pico de ingestão, se possível.
   - Efeito: impede que reindex consuma recursos sem limite.

2. **Escalar horizontalmente ou separar o workload de reindex em cluster dedicado:** rode reindex em um cluster de staging e faça remap para o de produção. Efeito: isolamento total do problema.

3. **Adicionar alerta sobre duração de reindex** — assim detecta-se quando uma execução normal (90min) não é cumprida, sem esperar a degradação escalar.

4. **Ajustar o query cache size** (aumentar para 1–2GB se heap permitir) **e/ou revisar as queries para serem mais cache-friendly** — efeito: reduz latências de search quando em condições normais.

5. **Separar cargas de trabalho:** colocar o índice de reindex em nó com mais recursos, ou limitar concorrência de bulk com `indexing_pressure` settings. Efeito: evita que um workload contamine o outro.

6. **Revisar o baseline de ingestão** e definir *rate limiting* no pipeline de ingestão, para evitar picos indeterminados. Efeito: previsibilidade de carga.
