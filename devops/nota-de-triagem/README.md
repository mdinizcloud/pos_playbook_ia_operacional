---
nome: Nota de triagem de alerta
descricao: Transforma um alerta cru do Sentinel em uma nota de triagem padronizada de 5 campos
versao: 1.0.0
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
