---
nome: Análise de causa-raiz de degradação
descricao: Cruza configuração, métricas e logs de um sistema e chega à causa-raiz de uma degradação, separando causa de consequência
versao: 1.0.1
tags: [causa-raiz, incidente, elasticsearch, sre]
inputs:
  - nome: config
    descricao: Arquivo de configuração do sistema (por exemplo, o yaml do cluster) versionado no repositório de infra
  - nome: metricas
    descricao: Série de métricas do período da degradação (tabela com timestamp e valores)
  - nome: logs
    descricao: Trecho dos logs do componente cobrindo o mesmo período das métricas
---

# Análise de causa-raiz de degradação

## Objetivo

Chegar à causa-raiz de uma degradação a partir de três artefatos de fontes diferentes: a configuração do sistema, as métricas do período e os logs do componente. O prompt cruza os três, separa causa de consequência e diz o que os dados não permitem concluir.

## Quando usar

- Quando uma degradação já tem configuração, métricas e logs levantados.
- Quando é preciso reusar a mesma análise trocando só o pacote de artefatos.

## Como usar

Preencha `{{config}}`, `{{metricas}}` e `{{logs}}` com os três artefatos do mesmo período.

## Exemplo

Entrada: a configuração `cerebro.yaml`, as métricas das duas últimas horas e o trecho de logs de um nó do Cerebro (checkpoint 03).

Início da saída:

## Causa-raiz
O reindex agendado para 02:00 (task 88123) não terminou no prazo normal (~03:30) e ainda estava rodando às 09:58 (41%). Ele disputa heap, I/O e threads de escrita com o tráfego normal. Por volta das 09:00 a carga de indexação mais que dobrou (4.200 → 9.800 docs/s), o heap passou de 79% e o nó entrou em pressão de memória, que degradou a busca e levou ao circuit breaker. O vínculo entre o reindex e o pico de indexação é a hipótese mais provável, não um fato provado (ver limites).

A análise completa está em [`checkpoint_03/execucao.md`](../../checkpoint_03/execucao.md).

## Limitações

- A conclusão depende da qualidade dos artefatos. Sem métricas por shard ou o estado da tarefa de reindex, o prompt mostra a causa mais provável e diz o que falta.
- Os artefatos são enviados a um modelo externo. Antes de usar em produção, sanitize nomes de nós, de índices, de tenants, hostnames e IPs.
- As ações propostas são recomendações e precisam de validação humana antes de serem aplicadas.
