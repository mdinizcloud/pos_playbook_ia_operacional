---
nome: Plano de migração em etapas reversíveis
descricao: Segundo elo da cadeia, transforma o diagnóstico em um plano de migração incremental com critérios de avanço e de volta atrás
versao: 1.0.0
tags: [migracao, pipeline, plano, rollback]
inputs:
  - nome: diagnostico
    descricao: Diagnóstico produzido pelo elo anterior da cadeia (estado atual, dependências e riscos)
  - nome: requisitos_migracao
    descricao: O que a migração precisa garantir (garantias, restrições e limites de risco)
---

# Plano de migração em etapas reversíveis

## Objetivo

Segundo elo da cadeia. Recebe o diagnóstico e propõe a migração em etapas, cada uma com objetivo, o que muda, dependentes afetados, critério para avançar e como voltar atrás.

## Quando usar

- Depois de rodar o `migracao-forge-diagnostico`.
- Quando a migração não pode ser uma virada única.

## Como usar

Preencha `{{diagnostico}}` com a saída do elo anterior e `{{requisitos_migracao}}` com os mesmos requisitos. Passe a saída para o elo seguinte, em `{{plano}}`.

## Exemplo

Entrada: o diagnóstico do Forge. A saída propôs uma estratégia de execução em paralelo (sombra), começando por uma etapa de levantamento das lacunas e pela estabilização do lote atual. Está em [`checkpoint_05/execucao.md`](../../checkpoint_05/execucao.md).

## Limitações

- O plano é tão bom quanto o diagnóstico recebido.
- Os critérios para avançar são sugestões e precisam de valores definidos pelo time (tolerâncias, períodos de observação).
