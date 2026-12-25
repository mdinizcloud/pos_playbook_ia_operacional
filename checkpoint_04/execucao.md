# Checkpoint 04 — Execução

**Modelo:** Gemini (gemini-helium-medium, via Antigravity CLI)

**Por que esse modelo:** a decisão pede comparação de alternativas e contas simples (excedente de vazão e volume acumulado), e o Gemini dá conta. Usei um provedor diferente do Claude para variar a análise. A saída foi copiada do terminal do Antigravity, por isso as tabelas aparecem com a formatação do terminal.

**Parâmetros:** `estado_atual` e `restricoes`, com o cenário do Relay do enunciado.

<details>
<summary>estado_atual</summary>

```text
Relay (barramento de eventos):
- throughput sustentado: 180k msgs/s
- pico observado no incidente da semana passada: 320k msgs/s por 25min
- retenção atual: 4h
- consumidores: Forge (ingestão), Sentinel (alerting em tempo real)
```

</details>

<details>
<summary>restricoes</summary>

```text
- alerting do Sentinel não pode atrasar mais que 60s (SLA com cliente)
- ingestão do Forge pode atrasar até 15min sem violar SLA
- orçamento de infra do trimestre já está 8% acima do previsto
- Steve Rogers lembra que o barramento antigo perdia mensagens sob pico,
  e perda de telemetry é inaceitável para um produto de observabilidade
```

</details>

**Output:**

```text


Dimensionamento do problema

A partir dos dados informados do Relay (180k msgs/s sustentado, pico de 320k msgs/s por 25 min = 1.500 s, retenção de 4h = 14.400 s):

• Excedente de vazão no pico: 320k - 180k = 140k msgs/s (+77,8% acima da capacidade sustentada).
• Volume total recebido em 25 min: 320k × 1.500 s = 480M msgs.
• Volume drenado na taxa sustentada (180k/s): 180k × 1.500 s = 270M msgs.
• Backlog acumulado ao final do pico: 140k × 1.500 s = 210M msgs.
• Atraso (lag) gerado no fim do pico: 210M / 180k = 1.166,7 s ≈ 19,4 min (viola o SLA do Sentinel de 60s em ~19× e ultrapassa o do Forge de 15 min).
• Tempo de drenagem pós-pico (premissa de tráfego pós-pico):
    • Se o tráfego caísse para 0 msgs/s: 19,4 min.
    • Se o tráfego voltar para 120k msgs/s (folga de 60k msgs/s): 210M / 60k = 3.500 s ≈ 58,3 min.
    • Se voltar para 150k msgs/s (folga de 30k msgs/s): 210M / 30k = 7.000 s ≈ 116,7 min (~1h57min).
• Folga de retenção (contagem de mensagens): a 180k msgs/s, 4h equivalem a ~2,59 bilhões de msgs. O backlog de 210M representa ~8,1% desse volume — se a retenção real for limitada por tempo e não por disco.

│ Dados ausentes e premissas explícitas: não há tamanho médio da mensagem (bytes), capacidade livre de disco/IOPS do Relay, nem o baseline normal pós-pico. Também não está explícito se os 180k msgs/s são o
│ limite do broker ou do consumer mais lento (Forge). Assume-se que o Relay em si suporta armazenar/persistir o pico em disco dentro das 4h sem descarte e que Sentinel processa payloads mais leves/filtrados
│ ou pode ter faixa dedicada.
──────
Estratégias comparadas

 Estratégia                                  │ Prós                         │ Contras                              │ Custo                           │ Risco de perda de dados │ Atende às restrições?
─────────────────────────────────────────────┼──────────────────────────────┼──────────────────────────────────────┼─────────────────────────────────┼─────────────────────────┼──────────────────────────────
 1. Priorização / canais separados (Sentinel │ Protege o SLA de 60s do      │ Não reduz o backlog do Forge (~19,4  │ Baixo (reaproveita o cluster    │ Nenhum, se a retenção   │ Parcial: atende Sentinel
 × Forge)Tópicos/filas e pools de            │ Sentinel mesmo sob backlog   │ min sem capacidade extra ainda       │ atual; overhead mínimo de       │ em disco aguentar as 4h │ (≤60s), orçamento e zero
 consumidores independentes; Sentinel tem    │ de 210M no Forge; mudança de │ ultrapassa os 15 min em ~4,4 min).   │ partições/consumidores).        │ + margem de drenagem.   │ perda; sozinha fica no
 prioridade de I/O e CPU sobre o Forge.      │ baixo custo de infra.        │                                      │                                 │                         │ limite/falha no Forge (15
                                             │                              │                                      │                                 │                         │ min).
 2. Autoscaling de consumidores (burst no    │ Drena os 140k msgs/s         │ Se mantido sem teto rígido, explode  │ Alto se dimensionado para       │ Baixo, desde que o      │ Parcial: atende SLAs e zero
 Forge e Sentinel)Escala horizontal          │ excedentes sem atrasar       │ o orçamento (já +8%); rebalance      │ 320k/s contínuo; Médio/Baixo se │ broker suporte o fan-   │ perda; risco de violar o
 automática do número de partições/workers   │ Sentinel nem Forge; resolve  │ durante pico pode piorar lag se não  │ acionado só durante os 25 min   │ out de escrita/leitura  │ teto orçamentário se sem
 quando o lag cresce.                        │ picos prolongados.           │ for bem ajustado.                    │ de pico (com cap de réplicas).  │ e não haja OOM/throttle │ limite de escala.
                                             │                              │                                      │                                 │ no sink.                │
 3. Dead-letter queue (DLQ) / fila de atraso │ Evita derrubar o caminho     │ Complexidade operacional             │ Baixo–Médio (storage assíncrono │ Baixo (desde que o      │ Parcial: bom para zero perda
 (spillover)Desvia excesso não processado    │ principal e preserva 100% da │ (reconciliação, ordenação fora de    │ costuma ser mais barato que     │ desvio para DLQ seja    │ e orçamento; exige acoplar
 para fila secundária/storage frio e         │ telemetria para              │ sequência, reingestão); exige        │ brokers quentes, mas adiciona   │ durável e monitorado).  │ priorização para não quebrar
 reprocessa após o pico.                     │ reprocessamento posterior.   │ cuidado para não atrasar alertas do  │ manutenção).                    │                         │ os 60s do Sentinel.
                                             │                              │ Sentinel.                            │                                 │                         │
 4. Isolamento por tenant (sharding /        │ Contém o noisy neighbor      │ Requer particionamento e             │ Baixo–Médio (mais               │ Nenhum, pois o excesso  │ Parcial: protege demais
 bulkhead) + fair queueingSepara fluxos de   │ (como no incidente típico de │ rebalanceamento cuidadoso; um tenant │ partições/metadados e           │ fica enfileirado por    │ tenants e orçamento; não
 clientes barulhentos em partições/filas     │ pico de um cliente grande);  │ isolado ainda acumula os 210M para o │ observabilidade por tenant; não │ tenant sem descarte.    │ resolve sozinho o SLA do
 lógicas com scheduling justo.               │ outros tenants mantêm 60s.   │ Forge dele.                          │ exige dobrar cluster).          │                         │ Forge para o tenant em pico.
 5. Rate limiting / drop na entrada (load    │ Mantém lag baixo para tudo   │ Descarta ou força retry infinito nos │ Muito baixo.                    │ Alto (conflita          │ Não: viola a regra de perda
 shedding)Rejeita ou limita mensagens acima  │ que entra; custo previsível  │ clientes; se o cliente não tiver     │                                 │ diretamente com a       │ zero de telemetria.
 de 180k msgs/s na borda do Relay.           │ e zero sobrecarga nos        │ buffer local, há perda direta de     │                                 │ restrição inegociável   │
                                             │ consumidores.                │ telemetria.                          │                                 │ de perda zero).         │
 6. Apenas aumentar retenção/buffer (ex.: 4h │ Simples e reduz risco de     │ Não reduz o lag em nada (Sentinel    │ Baixo–Médio (disco adicional).  │ Nenhum (até o disco     │ Não: viola SLA do Sentinel
 → 12h)Amplia disco do Relay sem mudar       │ expiração em picos maiores.  │ ainda sofre ~19,4 min de atraso);    │                                 │ encher).                │ (60s) e do Forge (15 min).
 consumo nem prioridade.                     │                              │ apenas adia o problema.              │                                 │                         │
──────
Recomendação

Combinação recomendada: Priorização de canais (Sentinel separado do Forge) + fair queueing/isolamento por tenant no caminho de entrada + autoscaling elástico com teto (capped burst) apenas para o Forge.

• Por que vence as outras:
    1. Priorização (estratégia 1) resolve imediatamente e a baixo custo o SLA mais rígido (Sentinel ≤ 60s): mesmo que o Forge acumule 210M msgs, o caminho crítico de alertas nunca fica atrás da ingestão
    pesada.
    2. Isolamento/fair queueing por tenant (estratégia 4) impede que um único cliente gerando +140k msgs/s degrade o alerting ou a ingestão dos demais.
    3. Autoscaling com teto (burst curto) no Forge (estratégia 2) fecha os ~4,4 min de diferença que faltariam para o Forge cumprir os 15 min em um pico de 25 min, pagando computação extra apenas durante
    janelas curtas em vez de provisionar 320k/s fixo (respeitando o orçamento já +8%).
• A que custo (o que se abre mão):
    • Maior complexidade de operação (duas trilhas de consumo independentes, métricas por tenant e políticas de escala/teto).
    • Aceita-se atraso temporário de ingestão (até 15 min) apenas para o tenant gerador do pico no Forge, em vez de tentar manter ingestão em tempo real global.
    • Se um pico superar o teto de burst aprovado pela área financeira, o Forge ainda pode encostar no limite de 15 min — troca consciente para não estourar o orçamento nem perder dados.
• Por que as demais ficaram de fora ou para depois:
    • Rate limiting/drop na entrada foi descartado por violar a regra inegociável de zero perda de telemetria.
    • Apenas aumentar retenção foi descartado por não proteger nenhum SLA de latência.
    • DLQ/spillover fica como fase 2 (evolução) caso apareçam picos maiores que 4h de retenção ou que excedam o disco disponível, para evitar pagar agora a complexidade de reprocessamento e ordenação fora
    de sequência.

──────
Plano de implantação

1. Instrumentar o baseline real (pré-requisito): medir tamanho médio da mensagem (bytes), uso de disco/IOPS sob 180k msgs/s, taxa normal fora de pico e onde está o gargalo real (broker × Forge × Sentinel).
    • O que medir: bytes/s de escrita/leitura, uso de disco projetado para 4h, e consumer_lag separado por sistema.
2. Separar o consumo (Sentinel × Forge): criar grupos/filas/canais independentes com cotas de I/O e CPU prioritárias para o Sentinel.
    • O que medir: sentinel_lag_seconds (meta: p99 ≤ 60s em teste de carga a 320k/s por 25 min).
3. Ativar fair queueing / isolamento lógico por tenant: evitar monopólio de partição por um único cliente.
    • O que medir: lag_por_tenant dos clientes não-ofensores durante simulação de pico (meta: sem degradação relevante).
4. Configurar autoscaling elástico com teto (cap) no Forge: escalar por consumer_lag e taxa de entrada, com cooldown controlado para evitar thrashing e limite máximo alinhado ao orçamento aprovado.
    • O que medir: forge_lag_seconds (meta: ≤ 900s), tempo de drenagem pós-pico e custo adicional de computação por evento de pico.
5. Validar com teste de carga controlado (game day): injetar 320k msgs/s por 25 min em staging (ou replay) confirmando zero mensagens perdidas (produzidas == confirmadas no Forge e Sentinel).
    • O que medir: contagem de mensagens in vs. out, taxa de erro/rejeição (0%) e disparo correto de alertas do Sentinel.

──────
Premissas e riscos

• Premissa de gargalo: os números não confirmam se 180k msgs/s é o limite do broker Relay ou dos consumidores; se o próprio broker saturar em 320k/s, apenas separar/escalar consumidores não evita falha de
escrita — será necessário particionamento horizontal do Relay.
• Premissa de armazenamento: sem o tamanho médio do payload, não é possível garantir que 210M msgs (nem 4h de pico) cabem no disco atual; risco de disk full silencioso.
• Risco de cascata no Forge: escalar consumidores do Forge em burst pode empurrar a saturação para o banco/warehouse downstream se ele não aceitar a escrita extra.
• Risco de orçamento: múltiplos picos de 25 min no mesmo mês podem somar custo de burst acima do previsto; o teto de réplicas precisa de alerta de custo associado.
• Risco de reprocessamento fora de ordem: se a fase 2 (DLQ/spillover) for adicionada no futuro, o Sentinel e o Forge precisarão lidar com eventos atrasados/fora de ordem sem gerar falsos alertas nem
duplicidades.
```
