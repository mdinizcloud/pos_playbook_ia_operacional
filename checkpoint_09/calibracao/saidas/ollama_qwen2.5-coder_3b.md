## Causa-raiz
A degradação parece ser causada por um problema de memória e a sobrecarga de memória em tempo de execução, que leva ao bloqueio de novas operações de indexação e busca.

## Linha do tempo
- **2026-05-13 08:00 UTC**: Reindexamento iniciado. Logs indicam que cerca de 38% dos documentos foram indexados.
- **2026-05-13 08:14:33 UTC**: Garbage Collection (GC) gerou 620ms e 1 coleção, reduzindo a memória de 4.9GB para 3.1GB.
- **2026-05-13 08:41:07 UTC**: Indexing Memory Controller avisa que o índice 'logs-2026.05' está sobrecarregado de escritas.
- **2026-05-13 09:03:55 UTC**: Write thread pool queue at 150/200, indicando um problema de buffer de escrita.
- **2026-05-13 09:12:48 UTC**: Segundo GC, durou 1.1s e 2 coleções, reduzindo a memória de 6.3GB para 5.9GB.
- **2026-05-13 09:20:02 UTC**: Reindexamento progresso para cerca de 40% dos documentos.
- **2026-05-13 09:31:17 UTC**: Criação de um circuit breaker 'parent' com 86% de uso, sugerindo um limite de memória.
- **2026-05-13 09:44:29 UTC**: Query lentas no índice 'logs-2026.05', levando a problemas de cache e sobrecarga.
- **2026-05-13 09:51:08 UTC**: Write thread pool queue at 188/200.
- **2026-05-13 09:58:41 UTC**: Circuit breaker tripped 'parent' com 96% de uso, sugindo um limite de memória mais alto.
- **2026-05-13 09:58:43 UTC**: EsRejectedExecutionException, indicando que a memória está esgotada para novas operações.
- **2026-05-13 09:58:44 UTC**: Reindexamento progresso para cerca de 41% dos documentos.
- **2026-05-13 10:01:12 UTC**: SearchService retorna resultados parciais, com 11/12 shards falhando.
- **2026-05-13 10:03:39 UTC**: Write thread pool rejected 1284 bulk requests in last 5 minutes.
- **2026-05-13 10:05:50 UTC**: SearchService retorna erro de circuit breaker, indicando memória esgotada.

## Causa x consequência
| Sintoma | Tipo | Justificativa |
| --- | --- | --- |
| Reindexamento progresso para cerca de 38% dos documentos | Causa | Reindexamento começou e a progressão é lenta. |
| Garbage Collection (GC) gerou 620ms e 1 coleção | Causa | Garbage Collection demorou muito tempo e reduziu a memória. |
| Indexing Memory Controller avisa que o índice 'logs-2026.05' está sobrecarregado de escritas | Causa | Logs indicam que a escrita está consumindo muito tempo. |
| Write thread pool queue at 150/200 | Consequência | Write thread pool estourou o limite de memória, indicando que a memória está esgotada. |
| Write thread pool queue at 188/200 | Consequência | Write thread pool estourou o limite de memória, indicando que a memória está esgotada. |
| Circuit breaker tripped 'parent' com 86% de uso | Consequência | Criação de um circuit breaker com uso alto indica que a memória está esgotada. |
| Circuit breaker tripped 'parent' com 96% de uso | Consequência | Criação de um circuit breaker com uso alto indica que a memória está esgotada. |
| EsRejectedExecutionException | Consequência | EsRejectedExecutionException indica que a memória está esgotada. |
| CircuitService retorna resultados parciais | Consequência | Erro de circuit breaker indica que a memória está esgotada. |
| SearchService retorna erro de circuit breaker | Consequência | Erro de circuit breaker indica que a memória está esgotada. |

## O que os dados não permitem concluir
- Não é possível concluir se a configuração atual é adequada para o volume de dados.
- Não é possível concluir se a sobrecarga de memória é causada por um problema no indexador ou em outro lugar.
- Não é possível concluir se a sobrecarga de memória é temporária ou permanente.

## Ação recomendada
### Contenção imediata
1. **Reduzir o tamanho da cache**: Aumentar o tamanho do cache pode ajudar a melhorar a performance durante a sobrecarga.
2. **Optimizar o reindexamento**: Ajustar o número de shards e replicas podem melhorar o desempenho do reindexamento.

### Correção de médio prazo
1. **Aumentar a memória do heap**: Aumentar o tamanho do heap do Elasticsearch pode melhorar a capacidade de processamento de dados e a capacidade de lidar com a sobrecarga de memória.
2. **Optimizar o mecanismo de indexação**: Melhorar o mecanismo de indexação, como a otimização do uso de recursos e a redução de operações de indexação desnecessárias.
3. **Ajustar a configuração do circuit breaker**: Ajustar o limite do circuit breaker pode melhorar a capacidade do Elasticsearch de lidar com a sobrecarga de memória.
