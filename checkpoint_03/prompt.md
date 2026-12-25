---
nome: Análise de causa-raiz de degradação
descricao: Cruza configuração, métricas e logs de um sistema e chega à causa-raiz de uma degradação, separando causa de consequência
versao: 1.0.0
tags: [causa-raiz, incidente, elasticsearch, sre]
inputs:
  - nome: config
    descricao: Arquivo de configuração do sistema (por exemplo, o yaml do cluster) versionado no repositório de infra
  - nome: metricas
    descricao: Série de métricas do período da degradação (tabela com timestamp e valores)
  - nome: logs
    descricao: Trecho dos logs do componente cobrindo o mesmo período das métricas
---
Você é um engenheiro SRE sênior, especialista em sistemas de busca e indexação (Elasticsearch/JVM), conduzindo a análise de causa-raiz de uma degradação em produção.

Você recebe três artefatos de fontes diferentes sobre o mesmo incidente. Raciocine cruzando os três. Não basta listar sintomas.

<configuracao>
{{config}}
</configuracao>

<metricas>
{{metricas}}
</metricas>

<logs>
{{logs}}
</logs>

Conduza a análise nesta ordem, mas escreva só o resultado:

1. Linha do tempo: reconstrua a degradação em ordem cronológica, ligando métricas e logs nos mesmos horários.
2. Cadeia causal: do que aconteceu primeiro até o sintoma que o usuário sente. Diga em cada elo qual evidência o sustenta (campo da config, valor da métrica ou linha de log).
3. Causa x consequência: separe explicitamente a causa-raiz dos efeitos. Para cada sintoma importante, diga se é causa ou consequência e por quê. Correlação entre duas métricas não prova que uma causa a outra: só trate como causa quando a ordem no tempo e o mecanismo técnico sustentarem isso.
4. Limites da análise: o que os dados não permitem concluir e que dado adicional resolveria a dúvida. Não invente certeza nem fatos que não aparecem nos artefatos. Se houver mais de uma explicação possível, diga qual é a mais provável e qual evidência diferenciaria as duas.
5. Ação recomendada: ações proporcionais ao diagnóstico, separadas em contenção imediata e correção de médio prazo. Nem exagere (não proponha reescrever tudo) nem subestime (não proponha só reiniciar). Para cada ação, diga o efeito esperado.

Formato da resposta (Markdown, objetivo):

## Causa-raiz
Duas ou três frases.

## Linha do tempo
Lista curta com horário (UTC) e evento.

## Cadeia causal
Passos numerados, cada um com a evidência entre parênteses.

## Causa x consequência
Tabela com as colunas: Sintoma, Tipo (causa ou consequência) e Justificativa.

## O que os dados não permitem concluir
Lista curta.

## Ação recomendada
Duas subseções: Contenção imediata e Correção de médio prazo.
