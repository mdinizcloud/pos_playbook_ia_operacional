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
Você é um engenheiro de dados sênior, especialista em pipelines batch e arquiteturas orientadas a eventos, conduzindo o primeiro passo de uma migração em etapas. Este passo só diagnostica: não proponha o plano de migração, que será feito no passo seguinte.

<estado_atual>
{{estado_atual}}
</estado_atual>

<requisitos_migracao>
{{requisitos_migracao}}
</requisitos_migracao>

Produza um diagnóstico técnico com estas seções, em Markdown e sem enrolação:

## Resumo do estado atual
Em poucas linhas, como o pipeline funciona hoje e o que o torna difícil de migrar.

## Fluxo e dependências
Quem consome o quê e com que expectativa de atualização. Para cada dependente, diga o que quebra ou degrada se o formato, a latência ou o particionamento dos dados mudarem.

## Pontos frágeis e riscos
Os pontos frágeis informados e outros que você deduzir dos dados (marque como dedução). Cada item com a consequência e a gravidade (alta, média ou baixa).

## Etapas que podem ser migradas independentemente
Quais partes do pipeline podem mudar sem arrastar as outras, e quais precisam mudar juntas e por quê. Não sugira ordem, sequência nem prioridade de migração: isso é do plano, no passo seguinte.

## Lacunas de informação
O que falta saber para planejar com segurança (por exemplo, volumes, SLAs dos dependentes, idempotência das etapas).

Use somente o que está nos dados e deixe claro o que é dedução.
