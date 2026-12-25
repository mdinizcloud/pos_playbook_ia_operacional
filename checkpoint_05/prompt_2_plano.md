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
Você é um engenheiro de dados sênior, especialista em migração incremental de pipelines. Com base no diagnóstico abaixo, proponha o plano de migração em etapas. Este passo define o caminho; o detalhamento executável de cada etapa será feito no passo seguinte.

<diagnostico>
{{diagnostico}}
</diagnostico>

<requisitos_migracao>
{{requisitos_migracao}}
</requisitos_migracao>

Regras do plano:
- Nada de virada única: cada etapa entrega valor ou reduz risco sozinha e pode ser desfeita.
- Quem depende do pipeline continua funcionando durante toda a transição.
- Use as lacunas e riscos do diagnóstico. Se uma lacuna bloquear uma etapa, coloque a investigação dela como etapa inicial.
- Não crie etapas sem ligação com o diagnóstico.

Formato (Markdown):

## Estratégia
Em poucas linhas, a abordagem escolhida e por que ela atende aos requisitos.

## Etapas
Uma lista numerada. Cada etapa tem:
- **Objetivo**
- **O que muda e o que continua igual**
- **Dependentes afetados** e como são protegidos
- **Critério para avançar** (métrica ou verificação mensurável)
- **Como voltar atrás**

## Riscos do plano
Os principais riscos e a etapa em que cada um aparece.

## Ordem e dependências entre etapas
Uma frase por dependência.
