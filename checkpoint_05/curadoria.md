# Checkpoint 05 — Curadoria

**Técnica:** encadeamento de prompts (*prompt chaining*). Quebrei a migração em três elos: diagnóstico, plano e detalhamento. Cada prompt diz o que NÃO deve fazer ("este passo só diagnostica", "sem mudar as etapas do plano"), e isso mantém cada saída no escopo certo. A saída de um elo entra como parâmetro do próximo (`diagnostico` e depois `plano`).

**O que refinei:** os três elos rodaram na primeira versão e a cadeia fechou: o diagnóstico marcou o que era dedução, o plano transformou as lacunas em etapa inicial de investigação e o detalhamento manteve as etapas na ordem do plano. O que não ficou bom: o elo 3 ficou muito longo (mais de 300 linhas) e repete o que está no plano. Num uso real eu pediria o detalhamento de uma etapa por vez, passando o número da etapa como parâmetro.
