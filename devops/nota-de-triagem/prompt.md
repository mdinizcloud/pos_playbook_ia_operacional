---
nome: Nota de triagem de alerta
descricao: Transforma um alerta cru do Sentinel em uma nota de triagem padronizada de 5 campos
versao: 1.0.2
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
ESCALAR PARA: time responsável pelo sistema

Exemplos do padrão:

ALERTA: Relay - taxa de rejeição de ingestão acima de 2% por 5min
IMPACTO: ingestão de telemetry degradada para ~12% dos tenants
HIPÓTESE INICIAL: deploy do Relay às 09:14 reduziu o buffer de ingestão
AÇÃO IMEDIATA: rollback iniciado via Argo CD
ESCALAR PARA: time do Relay

ALERTA: Forge - lag de ingestão acima de 15min
IMPACTO: dashboards do Sentinel atrasados para todos os tenants
HIPÓTESE INICIAL: pico de volume do tenant acme-corp saturou o consumer
AÇÃO IMEDIATA: aumento manual de partições do consumer do Relay
ESCALAR PARA: time de dados

ALERTA: Cerebro - latência de busca p99 acima de 4s
IMPACTO: investigação de incidentes lenta para o time interno
HIPÓTESE INICIAL: reindexação noturna não concluiu antes do horário comercial
AÇÃO IMEDIATA: pausar reindexação e priorizar shard quente
ESCALAR PARA: time de busca

Regras:
- Escreva em português.

Alerta cru:
<alerta>
{{alerta_cru}}
</alerta>

Responda apenas com a nota de cinco linhas.
