# Checkpoint 07 — A biblioteca vira código

**Repositório:** https://github.com/mdinizcloud/pos_playbook_ia_operacional

Usei o template [`prompt-registry`](https://github.com/fabricioveronez/prompt-registry) como ponto de partida (clonei e criei um repositório novo). O repositório tem 8 prompts, todos em `devops/`, cada um numa pasta com `prompt.md` e `README.md`, ambos com o mesmo frontmatter.

## Prompt de exemplo no formato completo: `devops/nota-de-triagem`

`prompt.md`:

````markdown
---
nome: Nota de triagem de alerta
descricao: Transforma um alerta cru do Sentinel em uma nota de triagem padronizada de 5 campos
versao: 1.0.1
tags: [alerta, triagem, plantao, sre]
inputs:
  - nome: alerta_cru
    descricao: Texto bruto do alerta, como chega do Sentinel ou do sistema de origem
---
Você é um engenheiro SRE de plantão. Sua tarefa é transformar um alerta cru em uma nota de triagem no padrão do time, para o próximo turno entender a situação em segundos.

A nota tem sempre estes cinco campos, nesta ordem, um por linha, sem linhas em branco e sem texto antes ou depois:

ALERTA: sistema afetado e a métrica que disparou, com o limiar
IMPACTO: quem ou o que é afetado
HIPÓTESE INICIAL: causa provável, baseada no que o alerta informa
AÇÃO IMEDIATA: a primeira ação que o plantão já tomou ou deve tomar
ESCALAR PARA: @handle do time e a condição de tempo para escalar

Exemplos do padrão:

ALERTA: Relay - taxa de rejeição de ingestão acima de 2% por 5min
IMPACTO: ingestão de telemetry degradada para ~12% dos tenants
HIPÓTESE INICIAL: deploy do Relay às 09:14 reduziu o buffer de ingestão
AÇÃO IMEDIATA: rollback iniciado via Argo CD
ESCALAR PARA: @relay-core se a rejeição não cair em 10min

ALERTA: Forge - lag de ingestão acima de 15min
IMPACTO: dashboards do Sentinel atrasados para todos os tenants
HIPÓTESE INICIAL: pico de volume do tenant acme-corp saturou o consumer
AÇÃO IMEDIATA: aumento manual de partições do consumer do Relay
ESCALAR PARA: @data-platform se lag não estabilizar em 20min

ALERTA: Cerebro - latência de busca p99 acima de 4s
IMPACTO: investigação de incidentes lenta para o time interno
HIPÓTESE INICIAL: reindexação noturna não concluiu antes do horário comercial
AÇÃO IMEDIATA: pausar reindexação e priorizar shard quente
ESCALAR PARA: @search-infra se p99 não cair em 15min

Regras:
- Cada campo cabe em uma linha curta. A nota inteira tem no máximo 8 linhas.
- Use só o que o alerta informa. Não invente números, horários nem nomes que não aparecem nele. Quando a causa não estiver clara, escreva a hipótese como hipótese.
- Os exemplos mostram só o formato. Não copie limiares, números, horários nem nomes deles: use os valores do alerta cru. Só cite um limiar se ele aparecer no alerta.
- O campo ESCALAR PARA sempre tem um handle no formato @palavra e uma condição de tempo. Use o handle do time dono do sistema: Relay é @relay-core, Forge é @data-platform e Cerebro é @search-infra. Para um sistema que não está nessa lista, monte o handle como @nome-do-sistema-core, em minúsculas.
- Escreva em português, mantendo termos técnicos e nomes de sistemas como no alerta.

Alerta cru:
<alerta>
{{alerta_cru}}
</alerta>

Responda apenas com a nota de cinco linhas.
````

`README.md`:

````markdown
---
nome: Nota de triagem de alerta
descricao: Transforma um alerta cru do Sentinel em uma nota de triagem padronizada de 5 campos
versao: 1.0.1
tags: [alerta, triagem, plantao, sre]
inputs:
  - nome: alerta_cru
    descricao: Texto bruto do alerta, como chega do Sentinel ou do sistema de origem
---

# Nota de triagem de alerta

## Objetivo

Padronizar a nota que o plantonista abre quando o Sentinel dispara um alerta. Transforma o alerta cru em uma nota de cinco campos (ALERTA, IMPACTO, HIPÓTESE INICIAL, AÇÃO IMEDIATA, ESCALAR PARA), curta e no mesmo formato para todo o time.

## Quando usar

- Ao abrir a nota de um alerta.
- Na passagem de turno, para o próximo plantonista ler a situação em segundos.

## Como usar

Cole o texto do alerta no lugar de `{{alerta_cru}}`. O padrão da nota é ensinado ao modelo por três exemplos que ficam dentro do prompt.

## Exemplo

Entrada:

```text
2026-05-13 03:11:00 UTC [Relay] ingest reject rate 6% for 8min, tenant wakanda-systems,
buffer saturated after deploy 02:55
```

Saída:

```text
ALERTA: Relay - taxa de rejeição de ingestão em 6% por 8min
IMPACTO: ingestão degradada para o tenant wakanda-systems por saturação do buffer
HIPÓTESE INICIAL: deploy às 02:55 saturou o buffer de ingestão
AÇÃO IMEDIATA: avaliar rollback do deploy das 02:55 e acompanhar a taxa de rejeição
ESCALAR PARA: @relay-core se a rejeição não cair em 10min
```

## Limitações

- O handle do campo `ESCALAR PARA` só é conhecido para Relay (`@relay-core`), Forge (`@data-platform`) e Cerebro (`@search-infra`). Para outro sistema o prompt monta `@nome-do-sistema-core`, que é uma suposição e precisa ser conferida.
- A hipótese e a ação vêm só do texto do alerta, sem consultar nada do ambiente.
- A nota deve ter no máximo 8 linhas, mas isso depende do modelo seguir a regra.
````

## Como mapeei o playbook nas convenções do template

- **Categoria:** todos os prompts caem em `devops/` (triagem de pods, alerta, causa-raiz, NetworkPolicy, filas e migração de pipeline são SRE e operação), então não criei categoria nova.
- **Uma pasta por prompt, nomeada pelo resultado:** `triagem-de-pods`, `nota-de-triagem`, `causa-raiz`, `decisao-de-backpressure`, `networkpolicy-sentinel`. A cadeia do Checkpoint 05 virou três pastas, uma por elo (`migracao-forge-diagnostico`, `migracao-forge-plano` e `migracao-forge-detalhamento`), porque o template define um prompt por pasta.
- **Parâmetros:** os `{{placeholders}}` do `prompt.md` são exatamente os itens do campo `inputs` do frontmatter (por exemplo, `alerta_cru`, `snapshot`, `config`, `metricas` e `logs`).
- **Versão e commits:** todos nasceram na `versao: 1.0.0`. As mudanças depois dos testes subiram para `1.0.1` e entraram com commit semântico com o escopo da categoria (por exemplo, `fix(devops): ...`).
- **Índices:** o `README.md` da raiz e o `devops/README.md` listam os 8 prompts.
- **O que acrescentei ao template:** o `promptfooconfig.yaml` ao lado do `prompt.md` (Checkpoints 08 a 10), o `rubrica.md` do prompt de causa-raiz, o workflow em `.github/workflows` e as pastas `checkpoint_NN/` com as entregas. Também atualizei o `CLAUDE.md`, que dizia que o repositório não tinha testes nem pipeline.
