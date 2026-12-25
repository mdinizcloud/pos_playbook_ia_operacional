# Checkpoint 06 — Execução

**Modelo:** Claude Sonnet, na geração e na verificação.

**Por que esse modelo:** é um artefato de segurança, e eu queria um modelo bom em seguir regras literais (não inventar labels, não deixar regra allow-all) e em criticar a própria saída. Os dados são fictícios.

**Parâmetros:** `manifesto_permissivo`, `regras_padrao` e `mapa_de_servicos`, com os valores do enunciado.

<details>
<summary>manifesto_permissivo</summary>

```yaml
# manifesto barrado pela revisão de segurança — permissivo demais
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sentinel-allow
  namespace: sentinel-prod
spec:
  podSelector: {}          # aplica a todos os pods do namespace
  policyTypes:
    - Ingress
    - Egress
  ingress:
    - {}                   # libera QUALQUER origem
  egress:
    - {}                   # libera QUALQUER destino
```

</details>

<details>
<summary>regras_padrao</summary>

```text
NetworkPolicy para o namespace "sentinel-prod":
- pods do Sentinel só aceitam tráfego de entrada do Relay (consumo de
  eventos) e do gateway de API da plataforma
- pods do Sentinel só fazem saída para: Forge (warehouse, porta 5432),
  Cerebro (busca, porta 9200) e DNS interno
- nada de "allow all" em ingress ou egress
- política default-deny explícita no namespace
- toda regra precisa de comentário dizendo qual fluxo legítimo ela libera
```

</details>

<details>
<summary>mapa_de_servicos</summary>

```text
Sentinel     → namespace sentinel-prod, pods com label app=sentinel
Relay        → namespace relay-prod,    pods com label app=relay
API gateway  → namespace edge,          pods com label app=api-gateway
Forge        → namespace forge-prod,    pods com label app=forge,   porta 5432 (Postgres do warehouse)
Cerebro      → namespace cerebro-prod,  pods com label app=cerebro, porta 9200 (Elasticsearch)
DNS interno  → namespace kube-system,   pods com label k8s-app=kube-dns, porta 53
```

</details>

## v1 — geração

```yaml
# Default-deny explícito: bloqueia todo ingress e egress de todos os pods de
# sentinel-prod. Sem regras de liberação, nada passa. As políticas abaixo
# abrem apenas os fluxos legítimos (NetworkPolicies são aditivas).
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: sentinel-prod
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
---
# Libera a entrada nos pods do Sentinel somente a partir do Relay e do API gateway.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sentinel-allow-ingress
  namespace: sentinel-prod
spec:
  podSelector:
    matchLabels:
      app: sentinel
  policyTypes:
    - Ingress
  ingress:
    # Fluxo legítimo: Relay (relay-prod) entrega eventos ao Sentinel (consumo de eventos).
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: relay-prod
          podSelector:
            matchLabels:
              app: relay
    # Fluxo legítimo: gateway de API da plataforma (edge) encaminha requisições ao Sentinel.
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: edge
          podSelector:
            matchLabels:
              app: api-gateway
---
# Libera a saída dos pods do Sentinel somente para Forge, Cerebro e DNS interno.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sentinel-allow-egress
  namespace: sentinel-prod
spec:
  podSelector:
    matchLabels:
      app: sentinel
  policyTypes:
    - Egress
  egress:
    # Fluxo legítimo: Sentinel consulta/grava no warehouse Postgres do Forge (5432/TCP).
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: forge-prod
          podSelector:
            matchLabels:
              app: forge
      ports:
        - protocol: TCP
          port: 5432
    # Fluxo legítimo: Sentinel faz buscas no Elasticsearch do Cerebro (9200/TCP).
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: cerebro-prod
          podSelector:
            matchLabels:
              app: cerebro
      ports:
        - protocol: TCP
          port: 9200
    # Fluxo legítimo: resolução de nomes pelo DNS interno (kube-dns, porta 53 UDP e TCP).
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
```

**Como cada regra do padrão foi atendida**

- **Ingress só de Relay e API gateway:** a política `sentinel-allow-ingress` tem dois itens em `from`, cada um combinando `namespaceSelector` (`relay-prod` / `edge`) com `podSelector` (`app=relay` / `app=api-gateway`).
- **Egress só para Forge, Cerebro e DNS:** a política `sentinel-allow-egress` tem exatamente três regras, com as portas 5432/TCP, 9200/TCP e 53 (UDP e TCP).
- **Sem allow-all:** nenhuma regra vazia (`- {}`) em ingress ou egress. O único `podSelector: {}` está no default-deny, que não tem regras de liberação.
- **Default-deny explícito:** `default-deny-all` seleciona todos os pods de `sentinel-prod` e declara `Ingress` e `Egress` sem regras.
- **Comentário em toda regra:** cada item de liberação tem um `#` descrevendo o fluxo que ele permite.

**Pontos ambíguos ou não resolvíveis só com o mapa**

1. **Portas de entrada:** o mapa não informa a porta em que o Sentinel recebe tráfego do Relay nem do API gateway. Para não inventar portas, essas regras de ingress não restringem porta, ou seja, liberam todas as portas dos pods do Sentinel para essas origens. Se você me passar as portas e os protocolos, eu as adiciono.
2. **Protocolo do DNS:** o mapa só diz "porta 53". Liberei UDP e TCP, que é o comportamento padrão do DNS (TCP é usado em respostas grandes e fallback). Se a política da empresa quiser só UDP, basta remover o item TCP.
3. **Direção do fluxo com o Relay:** o padrão diz que o Relay entra no Sentinel ("consumo de eventos"), e o egress não lista o Relay. Se o Sentinel precisar iniciar conexões ao Relay (por exemplo, para puxar eventos), o padrão atual não cobre isso e exigiria uma regra de egress adicional.
4. **Egress do Sentinel e kubelet/probes:** health checks do kubelet normalmente não são afetados por NetworkPolicy na maioria dos CNIs, mas isso depende do CNI. Se houver probes que falham após aplicar, o mapa não traz informação para tratar isso.

## Verificação e v2

Nesta etapa mandei à IA a v1, as regras e o mapa e pedi que ela (1) levantasse as perguntas de verificação de um revisor de segurança, (2) respondesse com evidência do YAML, (3) listasse os defeitos e (4) gerasse a v2.

# Revisão de segurança: NetworkPolicy `sentinel-prod` (v1)

## Perguntas e respostas

**Regras do padrão**

| # | Pergunta | Resposta (evidência no YAML) |
|---|---|---|
| 1 | Existe default-deny explícito no namespace, cobrindo ingress e egress? | **Sim.** `default-deny-all` tem `podSelector: {}` e `policyTypes: [Ingress, Egress]`, sem blocos `ingress:`/`egress:`. |
| 2 | O ingress dos pods Sentinel é limitado ao Relay e ao gateway? | **Sim.** `sentinel-allow-ingress` tem duas origens: `relay-prod`/`app=relay` e `edge`/`app=api-gateway`. |
| 3 | `namespaceSelector` e `podSelector` estão no mesmo item de `from`/`to` (AND) ou em itens separados (OR)? | **AND, correto.** Em todas as regras os dois seletores estão sob o mesmo `-`. Separados, qualquer pod do namespace ou qualquer pod com o label em qualquer namespace passaria. |
| 4 | O egress é limitado a Forge:5432, Cerebro:9200 e DNS? | **Sim.** Há três regras `to`, com portas 5432/TCP, 9200/TCP e 53/UDP+TCP, e os namespaces e labels batem com o mapa. |
| 5 | Há algum "allow all" (`{}`, `- {}`, `ipBlock 0.0.0.0/0`, regra sem `to`/`from`)? | **Não.** Nenhum `ipBlock` e nenhuma regra vazia. |
| 6 | Toda regra tem comentário com o fluxo que libera? | **Sim para as 5 regras.** As duas de ingress e as três de egress têm "Fluxo legítimo: …". O default-deny não tem regras de liberação e tem comentário de cabeçalho. |

**Riscos que o padrão não cita**

| # | Pergunta | Resposta |
|---|---|---|
| 7 | O ingress restringe portas? | **Não.** Nenhuma regra de ingress tem `ports`, então Relay e gateway alcançam qualquer porta dos pods Sentinel. O mapa não informa a porta do Sentinel, então não dá para fechar isso só com o material fornecido. |
| 8 | O egress restringe portas? | **Sim**, em todas as regras. |
| 9 | O default-deny atinge só o Sentinel? | **Não.** `podSelector: {}` isola todos os pods de `sentinel-prod`. Os allows só abrem `app=sentinel`. Se houver outro workload no namespace, ele fica sem tráfego. Não dá para saber pelo YAML se existe. |
| 10 | Os selectors de namespace dependem de label que o mapa não cita? | **Sim.** Usam `kubernetes.io/metadata.name`, label automática do Kubernetes ≥ 1.21. O mapa só dá os nomes dos namespaces. A premissa é razoável, mas não está documentada no manifesto. |
| 11 | O protocolo do DNS está definido no mapa? | **Não.** O mapa diz só "porta 53". UDP+TCP é a prática padrão (TCP é usado em respostas grandes), mas é uma premissa. |
| 12 | A direção do fluxo com o Relay é inequívoca? | **Não totalmente.** "Aceitar do Relay (consumo de eventos)" foi lido como Relay → Sentinel (push). Se o Sentinel puxar eventos, seria egress para o Relay, que o padrão proíbe. A v1 é coerente com o padrão literal. |
| 13 | As pontas opostas estão cobertas (ingress no Forge/Cerebro, egress no Relay/gateway)? | **Não dá para responder.** O manifesto só governa `sentinel-prod`. |
| 14 | O cluster aplica NetworkPolicy (CNI compatível)? | **Não dá para responder** pelo YAML. Sem CNI compatível, tudo isso é decorativo. |
| 15 | Há tráfego operacional não listado (métricas, probes) que o default-deny quebra? | **Não dá para responder.** Nada no mapa; adicionar regra seria inventar origem e porta. |
| 16 | O YAML é válido e as políticas são aditivas como o comentário afirma? | **Sim.** `apiVersion`/`kind`/`namespace` estão corretos, e o comentário sobre aditividade está certo. |

## Defeitos encontrados

Do mais grave ao menos grave. A v1 está estruturalmente correta: não achei erro de seletor nem regra permissiva. Os itens abaixo são lacunas e riscos residuais.

1. **Ingress sem restrição de portas** (pergunta 7). Relay e gateway alcançam todas as portas do Sentinel, o que é mais largo que o necessário. **Não corrigível** com o mapa, porque a porta do Sentinel não está nele.
2. **Default-deny afeta todos os pods do namespace** (pergunta 9). É o que o padrão pede ("default-deny explícito no namespace"), mas pode isolar totalmente outros workloads. **Não corrigível**, porque não sabemos se há outros pods.
3. **Premissa não documentada sobre o label `kubernetes.io/metadata.name`** (pergunta 10). Em cluster antigo, ou com label removida, as regras de namespace não casam e o tráfego legítimo é bloqueado (falha fechada). **Corrigível só em documentação**, com comentário no manifesto.
4. **Protocolo do DNS não definido no mapa** (pergunta 11). Risco baixo. A regra de DNS tem um comentário para duas portas. **Corrigível em documentação** (comentário por porta).
5. **Ambiguidade na direção do fluxo Relay↔Sentinel** (pergunta 12). Se for pull, o fluxo quebra. **Não corrigível**, porque exige decisão do dono do padrão.
6. **Cobertura das pontas opostas e da CNI não verificável** (perguntas 13 e 14). O manifesto sozinho não garante que os fluxos funcionem nem que sejam aplicados.

## Versão 2

Mudanças em relação à v1:
- Comentários que registram as premissas (label de namespace, DNS UDP+TCP).
- Ingress mantido sem `ports`, com comentário explícito de que isso é um ponto aberto. Não inventei porta.
- Nenhum seletor, label, porta ou namespace novo.

```yaml
# Default-deny explícito: bloqueia todo ingress e egress de TODOS os pods de
# sentinel-prod (podSelector vazio). Sem regras de liberação, nada passa.
# As políticas abaixo abrem apenas os fluxos legítimos (NetworkPolicies são aditivas).
# Premissa: os namespaces são selecionados pelo label automático
# kubernetes.io/metadata.name (Kubernetes >= 1.21).
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: sentinel-prod
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
---
# Libera a entrada nos pods do Sentinel somente a partir do Relay e do API gateway.
# PONTO ABERTO: sem restrição de portas, pois a porta de escuta do Sentinel não
# consta no mapa de serviços. Definir `ports` assim que for confirmada.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sentinel-allow-ingress
  namespace: sentinel-prod
spec:
  podSelector:
    matchLabels:
      app: sentinel
  policyTypes:
    - Ingress
  ingress:
    # Fluxo legítimo: Relay (relay-prod) entrega eventos ao Sentinel (consumo de eventos).
    # namespaceSelector + podSelector no mesmo item = AND (só app=relay em relay-prod).
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: relay-prod
          podSelector:
            matchLabels:
              app: relay
    # Fluxo legítimo: gateway de API da plataforma (edge) encaminha requisições ao Sentinel.
    # namespaceSelector + podSelector no mesmo item = AND (só app=api-gateway em edge).
    - from:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: edge
          podSelector:
            matchLabels:
              app: api-gateway
---
# Libera a saída dos pods do Sentinel somente para Forge, Cerebro e DNS interno.
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: sentinel-allow-egress
  namespace: sentinel-prod
spec:
  podSelector:
    matchLabels:
      app: sentinel
  policyTypes:
    - Egress
  egress:
    # Fluxo legítimo: Sentinel consulta/grava no warehouse Postgres do Forge (5432/TCP).
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: forge-prod
          podSelector:
            matchLabels:
              app: forge
      ports:
        - protocol: TCP
          port: 5432
    # Fluxo legítimo: Sentinel faz buscas no Elasticsearch do Cerebro (9200/TCP).
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: cerebro-prod
          podSelector:
            matchLabels:
              app: cerebro
      ports:
        - protocol: TCP
          port: 9200
    # Fluxo legítimo: resolução de nomes pelo DNS interno (kube-dns, porta 53).
    # O mapa não especifica protocolo; UDP (consultas comuns) e TCP (respostas
    # grandes/fallback) são liberados apenas na porta 53.
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
```

## Pontos em aberto

1. **Porta(s) de escuta do Sentinel.** Necessárias para restringir o ingress. Hoje Relay e gateway alcançam qualquer porta. É o principal risco residual.
2. **Outros workloads em `sentinel-prod`.** Se existirem, o default-deny os isola e eles precisarão de políticas próprias.
3. **Direção do fluxo Relay↔Sentinel.** Confirmar que o Relay empurra eventos. Se o Sentinel puxar, o padrão precisa ser revisto (egress para o Relay não é permitido hoje).
4. **Pontas opostas.** Verificar se `relay-prod`, `edge`, `forge-prod` e `cerebro-prod` têm default-deny próprio. Se tiverem, precisam de regras correspondentes (egress no Relay/gateway, ingress em Forge/Cerebro).
5. **CNI e versão do Kubernetes.** Confirmar que a CNI aplica NetworkPolicy e que o cluster é ≥ 1.21, para o label `kubernetes.io/metadata.name`.
6. **Tráfego operacional** (métricas, probes, logging). Não consta no padrão e está bloqueado. Qualquer liberação exige decisão do dono do padrão, com origem e porta definidas.
7. **Protocolo do DNS.** Confirmar com o dono do padrão se UDP+TCP está de acordo ou se só UDP é desejado.
