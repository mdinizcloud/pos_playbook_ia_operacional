## Causa-raiz
A degradação foi causada pela execução prolongada e descontrolada de uma tarefa de reindexação agendada (`reindex_job`), que consumiu excessivamente a memória heap do JVM (atingindo >90%) e saturou as threads de escrita. Isso provocou o disparo do *Circuit Breaker* e evicções massivas da cache, resultando em timeouts de busca e falhas parciais no cluster Elasticsearch.

## Linha do tempo
*   **08:14 UTC**: Primeiros sinais de pressão na GC Young; início da lentidão progressiva.
*   **08:41 UTC**: Throttling de indexação iniciado (`segment writing can't keep up`) devido à pressão de memória/IO.
*   **09:03 UTC**: Saturação da fila de threads de escrita (write queue > 75%).
*   **09:12 - 09:31 UTC**: GC Old frequente e lenta (>1s); Circuit Breaker avisa proximidade do limite (86% heap).
*   **09:58 UTC**: Ponto de ruptura: Circuit Breaker dispara (96% heap), bulk requests rejeitados, cache hit rate colapsa para ~29%.
*   **10:01 - 10:05 UTC**: Falhas completas de busca (CircuitBreakingException) e resultados parciais/incompletos para usuários.

## Cadeia causal
1.  **Início da Reindexação Pesada**: A tarefa `reindex_job` (agendada às 02:00) continua rodando às 08:00 com progresso lento (38%), indicando um gargalo ou volume inesperado. *(Evidência: Log INFO 08:02 "progress created [3.8M]/[10M]"; Config `schedule: "0 2 * * *"`, `avg_duration_min: 90`)*.
2.  **Pressão sobre a Memória Heap**: O processamento intensivo da reindexação consome memória do JVM, elevando o uso do heap gradualmente enquanto a GC luta para liberar espaço. *(Evidência: Métricas `heap_used_pct` sobe de 61% para 94%; Logs WARN GC increasing duration e frequency)*.
3.  **Saturação de Threads de Escrita**: À medida que a GC pausa o processo e a memória fica escassa, o throughput de indexação cai, fazendo com que novas requisições de escrita (bulk) se acumulem nas filas dos thread pools. *(Evidência: Logs WARN `write thread pool queue` subindo de 150/200 para 200/200 e rejeições `EsRejectedExecutionException`)*.
4.  **Colapso da Cache e Degradação de Busca**: Com o heap quase cheio, o Elasticsearch prioriza a estabilidade do nó, forçando a evicção agressiva da `query_cache`. Sem cache, as buscas tornam-se muito mais custosas (leitura de disco/segmentos não otimizados), aumentando a latência. *(Evidência: Métrica `cache_hit_pct` cai de 74% para 29%; Log DEBUG `search took [5031ms]`)*.
5.  **Disparo do Circuit Breaker**: O uso de memória ultrapassa o limite seguro definido pelo Circuit Breaker, interrompendo operações de busca e escrita para evitar OOM Kill do processo Java. *(Evidência: Log ERROR `CircuitBreakingException`; Métrica `heap_used_pct` 94-96% vs Config `jvm_heap: 8g`)*.
6.  **Impacto ao Usuário (Timeouts/Falhas)**: As buscas excedem o timeout configurado ou falham porque os shards estão indisponíveis/recusando conexões devido à carga interna. *(Evidência: Métrica `search_p99_ms` explode para 6700ms; Logs ERROR `partial results` e `all shards failed`)*.

## Causa x consequência

| Sintoma | Tipo | Justificativa |
| :--- | :--- | :--- |
| **Reindexação lenta/prolongada** | **Causa Raiz** | Inicia antes dos sintomas críticos de busca; é o gatilho que aumenta a carga de CPU/Memória além do normal para o horário. |
| **Uso elevado do Heap (>90%)** | Consequência | Resultado direto da alocação de memória pela tarefa de reindexação e objetos temporários da GC. |
| **Queda do Cache Hit Rate** | Consequência | Mecanismo de defesa do ES para liberar memória quando o heap está crítico; não é a causa original, mas agrava a latência. |
| **Latência de Busca (p99 > 6s)** | Consequência | Efeito combinado da falta de cache, pausas longas da GC e contenção de recursos de I/O/CPU. |
| **Rejeição de Bulk Writes** | Consequência | Fila de escrita cheia porque as threads estão bloqueadas por GC ou aguardando liberação de memória/buffer de indexação. |
| **Circuit Breaker Tripped** | Consequência | Proteção automática ativada pelo estado crítico de memória; sintoma final da cadeia, não a origem. |

## O que os dados não permitem concluir
1.  **Por que a reindexação está tão lenta?** Os logs mostram progresso baixo (41% após 8h, esperado terminar em 1,5h), mas não indicam se a causa é I/O disk bound, rede, ou conflito de locks. *Dado necessário: Métricas de Disk I/O (latency/throughput) e CPU steal time durante o período.*
2.  **Origem do tráfego de escrita adicional:** Há uma subida de `indexed_docs_per_s` (de 4200 para 12400). Não sabemos se isso é parte da reindexação (se ela escreve no mesmo índice/allocation) ou tráfego externo real. *Dado necessário: Decomposição das métricas de ingestão por fonte/tópico.*
3.  **Estado dos Shards Replicados:** O log menciona falha em 1/12 shards. Não sabemos se esse shard específico estava em recuperação ou offline antes do incidente. *Dado necessário: Status do cluster (`_cluster/health`) e logs de recovery de shards.*

## Ação recomendada

### Contenção imediata
1.  **Pausar ou Cancelar a Tarefa de Reindexação**: Executar `_tasks/_cancel` para a task ID `88123`.
    *   *Efeito esperado*: Alívio imediato da pressão no Heap e nas threads de escrita, permitindo que a GC recupere a memória e o Circuit Breaker resete.
2.  **Reduzir Temporariamente o Volume de Ingestão (Backpressure)**: Se a reindexação não puder ser cancelada imediatamente, aumentar o `refresh_interval` para `30s` ou `1m` via API dinâmica.
    *   *Efeito esperado*: Reduz a frequência de criação de segmentos e a pressão sobre o buffer de indexação, estabilizando a escrita.

### Correção de médio prazo
1.  **Isolar Recursos de Reindexação**: Mover a tarefa de reindexação para nós dedicados (node attributes) ou ajustar a concorrência (`requests_per_second`) do job de reindex para limitar o impacto no cluster principal.
    *   *Efeito esperado*: Garante que jobs batch não degradem a disponibilidade do serviço de busca em tempo real.
2.  **Ajustar Limites de Circuit Breaker e Heap**: Revisar a configuração de `indices.memory.index_buffer_size` e monitorar alertas proativos quando o heap passar de 80%, antes do trip do breaker. Considerar aumentar o heap se a carga legítima de reindexação for inevitável nesse horário.
    *   *Efeito esperado*: Maior resiliência do cluster a picos de memória, evitando falhas catastróficas (OOM/Breaker) e favorecendo degradação suave.
