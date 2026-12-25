---
nome: Triagem de pods do cluster
descricao: Recebe um snapshot do Kubernetes e devolve a triagem dos pods problemáticos com causa provável e próxima ação
versao: 1.0.1
tags: [kubernetes, sre, triagem, plantao]
inputs:
  - nome: snapshot
    descricao: Saída colada do kubectl (get pods, describe e logs) coletada por quem tem acesso ao cluster
---

# Triagem de pods do cluster

## Objetivo

Dar ao plantão uma triagem rápida e confiável da saúde dos pods de um cluster Kubernetes. Recebe um snapshot já coletado (`kubectl get pods`, `describe` e `logs`) e devolve os pods problemáticos com a causa provável de cada um e a próxima ação.

## Quando usar

- No início do plantão ou ao receber um alerta de pod.
- Quando alguém precisa de uma leitura padronizada do cluster sem interpretar o `kubectl` na mão.

## Como usar

Colete o snapshot e cole no lugar de `{{snapshot}}`. O prompt não acessa o cluster, só analisa o que foi colado.

## Exemplo

Entrada: snapshot com todos os pods saudáveis (Entrada 3 do checkpoint 01).

Saída:

**Resumo:** 4 pods no namespace `sentinel-prod`, 0 com problema. Gravidade geral: OK.

**Pods saudáveis:** sentinel-api-7d9c8b6f4-2xk9p, sentinel-api-7d9c8b6f4-h4m2t, sentinel-worker-5b8f9c8d-jq7rs, sentinel-scheduler-6c4d7f-nn8vx

Nenhum pod está em estado problemático. Todos estão `Running` com `READY 1/1`. O único reinício é do `sentinel-worker-5b8f9c8d-jq7rs` (1, há 3 dias), antigo, isolado e sem outro sintoma, então não conta como falha.

Os exemplos com pod em `CrashLoopBackOff` (OOMKilled), `ImagePullBackOff` e `Pending` estão em [`checkpoint_01/execucao.md`](../../checkpoint_01/execucao.md).

## Limitações

- Só enxerga o que está no snapshot. Sem `describe` e logs de um pod, ele diz que falta dado em vez de concluir.
- Não executa nenhum comando, as ações recomendadas são sugestões para o plantão.
- A gravidade geral (CRÍTICO, ATENÇÃO, OK) é uma avaliação do modelo e pode variar entre execuções.
