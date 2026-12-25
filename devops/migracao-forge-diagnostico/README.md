---
nome: Diagnóstico para migração de lote para eventos
descricao: Primeiro elo da cadeia de migração batch para event-driven, diagnostica o estado atual do pipeline, os acoplamentos e os riscos
versao: 1.0.1
tags: [migracao, pipeline, event-driven, diagnostico]
inputs:
  - nome: estado_atual
    descricao: Descrição do pipeline atual (ingestão, transformação, destino, pontos frágeis e dependentes)
  - nome: requisitos_migracao
    descricao: O que a migração precisa garantir (garantias, restrições e limites de risco)
---

# Diagnóstico para migração de lote para eventos

## Objetivo

Primeiro elo da cadeia de migração de um pipeline em lote (*batch*) para orientado a eventos. Faz só o diagnóstico: fluxo, dependentes, pontos frágeis, o que pode migrar de forma independente e o que ainda falta saber.

## Quando usar

- Antes de planejar qualquer migração de pipeline.
- Como entrada do prompt `migracao-forge-plano`.

## Como usar

Preencha `{{estado_atual}}` com a descrição do pipeline e `{{requisitos_migracao}}` com o que a migração precisa garantir. Passe a saída para o próximo elo, em `{{diagnostico}}`.

## Exemplo

Entrada: o cenário do Forge (cron de 60 min, 14 etapas em Spark, tabelas particionadas por hora, três dependentes). A saída resumiu o pipeline, montou a tabela de dependentes, listou 8 riscos marcando o que era dedução e as lacunas de informação. Está em [`checkpoint_05/execucao.md`](../../checkpoint_05/execucao.md).

## Limitações

- Usa só os dados informados. O que for dedução vem marcado, mas deve ser confirmado.
- Não propõe o plano, isso é feito pelo elo seguinte.
