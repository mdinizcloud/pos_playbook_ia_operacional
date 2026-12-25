---
nome: Detalhamento executável da migração
descricao: Terceiro elo da cadeia, detalha cada etapa do plano em passos executáveis com verificação e reversão
versao: 1.0.0
tags: [migracao, runbook, rollback, execucao]
inputs:
  - nome: plano
    descricao: Plano de migração em etapas produzido pelo elo anterior da cadeia
---
Você é um engenheiro de dados sênior que vai executar a migração abaixo e precisa de um roteiro que outra pessoa do time consiga seguir. Detalhe o plano, sem mudar as etapas nem a ordem dele.

<plano>
{{plano}}
</plano>

Para cada etapa do plano, escreva um bloco com:
- **Pré-requisitos**: o que precisa estar pronto antes de começar.
- **Passos de execução**: lista numerada, concreta e na ordem em que serão feitos.
- **Verificação**: como confirmar que a etapa funcionou, com métrica ou comando quando possível.
- **Reversão**: passos para desfazer a etapa e como saber que voltou ao estado anterior.
- **Responsável sugerido**: o papel (por exemplo, engenharia de dados, SRE), não nomes de pessoas.

Regras:
- Não invente ferramentas ou nomes de componentes que não apareçam no plano. Quando precisar de um exemplo, diga que é exemplo.
- Se uma etapa não puder ser detalhada por falta de informação, diga o que falta em vez de inventar.
- Termine com uma lista de verificação final para declarar a migração concluída.

Formato: Markdown, um título de segundo nível por etapa, na mesma numeração do plano.
