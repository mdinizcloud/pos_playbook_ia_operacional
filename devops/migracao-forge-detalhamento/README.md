---
nome: Detalhamento executável da migração
descricao: Terceiro elo da cadeia, detalha cada etapa do plano em passos executáveis com verificação e reversão
versao: 1.0.0
tags: [migracao, runbook, rollback, execucao]
inputs:
  - nome: plano
    descricao: Plano de migração em etapas produzido pelo elo anterior da cadeia
---

# Detalhamento executável da migração

## Objetivo

Terceiro elo da cadeia. Recebe o plano e detalha cada etapa em pré-requisitos, passos de execução, verificação, reversão e responsável sugerido, sem mudar as etapas nem a ordem.

## Quando usar

- Depois de aprovado o plano do `migracao-forge-plano`.
- Quando outra pessoa do time vai executar a migração.

## Como usar

Preencha `{{plano}}` com a saída do elo anterior.

## Exemplo

Entrada: o plano de migração do Forge. A saída detalhou cada etapa e fechou com uma lista de verificação final. Está em [`checkpoint_05/execucao.md`](../../checkpoint_05/execucao.md).

## Limitações

- A saída é longa. Para um plano grande, detalhe uma etapa por vez.
- Quando faltam informações, o prompt diz o que falta em vez de inventar ferramentas, mas os exemplos de comando precisam de revisão.
