# Checkpoint 01 — Execução

**Modelo:** Claude Sonnet

**Por que esse modelo:** a triagem exige cruzar status, eventos e logs e escrever uma causa provável com evidência, e o Sonnet faz esse raciocínio bem. Os dados são fictícios, então não precisei sanitizar nada. A latência não é crítica porque o plantonista roda o prompt sob demanda.

**Parâmetro:** `snapshot`, com os valores de exemplo do enunciado. Cada execução abaixo é a saída real da versão final do prompt.

## Entrada 1 — pod reiniciando

<details>
<summary>Snapshot usado como parâmetro</summary>

```text
$ kubectl get pods -n sentinel-prod
NAME                            READY   STATUS             RESTARTS       AGE
sentinel-api-7d9c8b6f4-2xk9p    1/1     Running            0              6d
sentinel-api-7d9c8b6f4-h4m2t    0/1     CrashLoopBackOff   14 (90s ago)   42m
sentinel-worker-5b8f9c8d-jq7rs  1/1     Running            0              6d
sentinel-scheduler-6c4d7f-nn8vx 1/1     Running            0              6d
$ kubectl describe pod sentinel-api-7d9c8b6f4-h4m2t -n sentinel-prod
    State:          Waiting
      Reason:       CrashLoopBackOff
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
    Limits:         memory: 512Mi
    Requests:       memory: 256Mi
Events:
  Type     Reason   Age                 From     Message
  ----     ------   ----                ----     -------
  Warning  BackOff  2m (x18 over 40m)   kubelet  Back-off restarting failed container api
$ kubectl logs sentinel-api-7d9c8b6f4-h4m2t -n sentinel-prod --previous
2026-05-13 10:14:02 [INFO]  [api] startup complete, version 2.9.1
2026-05-13 10:14:48 [INFO]  [cache] loading 6h alert cache (heap 410Mi/512Mi)
2026-05-13 10:15:10 [WARN]  [runtime] high GC pressure, heap 498Mi/512Mi
2026-05-13 10:15:12 [FATAL] [runtime] out of memory, shutting down process
```

</details>

**Output:**

**Resumo:** 4 pods no namespace `sentinel-prod`, 1 com problema. Gravidade geral: **ATENÇÃO** (a réplica restante da API está saudável, mas a capacidade está reduzida em 50% e o pod falha há 42 min).

**Pods com problema**

- **Pod:** `sentinel-api-7d9c8b6f4-h4m2t`
- **Estado:** `CrashLoopBackOff`, READY 0/1, 14 reinícios (o último há 90s), idade 42m.
- **Causa provável:** OOMKilled por estouro do limite de memória.
  - `describe`: Last State Terminated, Reason `OOMKilled`, Exit Code `137`, com limit de `512Mi` e request de `256Mi`.
  - Logs (`--previous`): às 10:14:48 `[cache] loading 6h alert cache (heap 410Mi/512Mi)`, às 10:15:10 `high GC pressure, heap 498Mi/512Mi`, e às 10:15:12 `[FATAL] out of memory`.
  - O pod sobe normalmente (`startup complete, version 2.9.1`) e morre ao carregar o cache de alertas de 6h, que consome quase todo o limite de 512Mi. O evento `BackOff` (x18 em 40m) é consequência desses reinícios, não a causa.
  - O snapshot não mostra por que o cache precisa de tanta memória nem se a versão 2.9.1 mudou esse comportamento. Isso é **hipótese a verificar**.
- **Ação recomendada:**
  1. Confirmar a versão da imagem e se houve deploy ou mudança de config recente (`kubectl rollout history deploy/sentinel-api -n sentinel-prod`), pois o pod tem só 42m de vida.
  2. Aumentar o memory limit do deployment (por exemplo, 1Gi, ajustando o request na mesma proporção) como mitigação imediata, e acompanhar o rollout.
  3. Se a mitigação não bastar ou houver mudança recente, reduzir a janela do cache (6h) via config ou fazer rollback para a versão anterior.
  4. Após estabilizar, validar o consumo real com `kubectl top pod -n sentinel-prod` e abrir item para o time dimensionar memória ou limitar o cache.

**Pods saudáveis:** `sentinel-api-7d9c8b6f4-2xk9p`, `sentinel-worker-5b8f9c8d-jq7rs`, `sentinel-scheduler-6c4d7f-nn8vx`

## Entrada 2 — pods que não sobem

<details>
<summary>Snapshot usado como parâmetro</summary>

```text
$ kubectl get pods -n sentinel-prod
NAME                            READY   STATUS             RESTARTS   AGE
sentinel-api-7d9c8b6f4-2xk9p    1/1     Running            0          6d
sentinel-api-7d9c8b6f4-zzp10    0/1     ImagePullBackOff   0          8m
sentinel-ingest-8f7a9c5b-4dkqm  0/1     Pending            0          8m
sentinel-scheduler-6c4d7f-nn8vx 1/1     Running            0          6d
$ kubectl describe pod sentinel-api-7d9c8b6f4-zzp10 -n sentinel-prod
    State:    Waiting
      Reason: ImagePullBackOff
    Image:    registry.aegis.io/sentinel-api:2.9.2
Events:
  Type     Reason   Age   From     Message
  ----     ------   ----  ----     -------
  Warning  Failed   7m    kubelet  Failed to pull image "registry.aegis.io/sentinel-api:2.9.2": manifest unknown
  Warning  Failed   7m    kubelet  Error: ErrImagePull
  Normal   BackOff  6m    kubelet  Back-off pulling image "registry.aegis.io/sentinel-api:2.9.2"
$ kubectl describe pod sentinel-ingest-8f7a9c5b-4dkqm -n sentinel-prod
    State:    Waiting
      Reason: Pending
    Requests: cpu: 2
Events:
  Type     Reason            Age   From               Message
  ----     ------            ----  ----               -------
  Warning  FailedScheduling  7m    default-scheduler  0/6 nodes are available: 6 Insufficient cpu
```

</details>

**Output:**

**Resumo:** 4 pods no namespace `sentinel-prod`, 2 com problema. Gravidade geral: **CRÍTICO**, porque o `sentinel-ingest` não tem nenhuma réplica rodando e a capacidade do `sentinel-api` está reduzida.

**Pods com problema**

- **Pod:** sentinel-api-7d9c8b6f4-zzp10
- **Estado:** 0/1, `ImagePullBackOff`, 0 reinícios, 8m de idade.
- **Causa provável:** o kubelet não conseguiu baixar a imagem `registry.aegis.io/sentinel-api:2.9.2`. O evento `Failed` informa `manifest unknown`, ou seja, o registry respondeu, mas a tag `2.9.2` não existe nele. As causas possíveis são tag errada no Deployment ou imagem nunca publicada. O `ErrImagePull` e o `BackOff` são consequência disso. O evento não indica problema de autenticação ou de rede.
- **Ação recomendada:**
  1. Confirmar no registry se a tag `2.9.2` existe para `sentinel-api`.
  2. Se não existir e o build não foi publicado, publicar a imagem (pipeline de CI). Se a tag estiver errada, corrigir a imagem no Deployment ou fazer rollback para a versão anterior (`kubectl rollout undo`).
  3. Verificar qual imagem o pod saudável `sentinel-api-7d9c8b6f4-2xk9p` está usando. O snapshot não mostra isso. É uma hipótese a verificar, para saber se o rollout mudou a versão.
  4. Depois da correção, confirmar que o pod fica `1/1 Running`.

- **Pod:** sentinel-ingest-8f7a9c5b-4dkqm
- **Estado:** 0/1, `Pending`, 0 reinícios, 8m de idade. Nunca foi agendado.
- **Causa provável:** falta de CPU no cluster. O evento `FailedScheduling` diz `0/6 nodes are available: 6 Insufficient cpu`. O pod pede `cpu: 2` (Requests) e nenhum dos 6 nodes tem 2 CPUs livres para reservar. O snapshot não mostra a alocação atual de cada node, então não dá para saber se o problema é cluster cheio ou requests inflados nos outros pods.
- **Ação recomendada:**
  1. Rodar `kubectl describe nodes` (seção Allocated resources) ou `kubectl top nodes` para ver a CPU livre por node.
  2. Se o cluster está sem folga, adicionar nodes (ou acionar o autoscaler, se houver) para liberar 2 CPUs.
  3. Se há folga real e o problema são requests altos em outros workloads, revisar esses requests. Reduzir o request do `sentinel-ingest` só é válido se 2 CPUs for um valor superdimensionado, o que deve ser confirmado com o time dono do serviço.
  4. Confirmar que o pod sai de `Pending` e chega a `Running`.

**Pods saudáveis:** sentinel-api-7d9c8b6f4-2xk9p, sentinel-scheduler-6c4d7f-nn8vx

## Entrada 3 — tudo saudável

<details>
<summary>Snapshot usado como parâmetro</summary>

```text
$ kubectl get pods -n sentinel-prod
NAME                            READY   STATUS    RESTARTS     AGE
sentinel-api-7d9c8b6f4-2xk9p    1/1     Running   0            6d
sentinel-api-7d9c8b6f4-h4m2t    1/1     Running   0            6d
sentinel-worker-5b8f9c8d-jq7rs  1/1     Running   1 (3d ago)   6d
sentinel-scheduler-6c4d7f-nn8vx 1/1     Running   0            6d
$ kubectl logs sentinel-api-7d9c8b6f4-2xk9p -n sentinel-prod --tail=3
2026-05-13 11:02:31 [INFO] [api] health check OK, 0 errors in the last 5min
2026-05-13 11:03:31 [INFO] [api] processed 4.2k alerts/min, p99 latency 120ms
2026-05-13 11:04:31 [INFO] [api] health check OK
```

</details>

**Output:**

**Resumo:** 4 pods no namespace `sentinel-prod`, 0 com problema. Gravidade geral: OK.

**Pods saudáveis:** sentinel-api-7d9c8b6f4-2xk9p, sentinel-api-7d9c8b6f4-h4m2t, sentinel-worker-5b8f9c8d-jq7rs, sentinel-scheduler-6c4d7f-nn8vx

Nenhum pod está em estado problemático. Todos estão `Running` com `READY 1/1`. O único reinício é do `sentinel-worker-5b8f9c8d-jq7rs` (1, há 3 dias), antigo, isolado e sem outro sintoma, então não conta como falha.
