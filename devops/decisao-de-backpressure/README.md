---
nome: Decisão de estratégia de backpressure
descricao: Compara estratégias de backpressure para um barramento ou fila sob sobrecarga e recomenda uma, pesando prós, contras e restrições
versao: 1.0.0
tags: [backpressure, filas, arquitetura, decisao]
inputs:
  - nome: estado_atual
    descricao: Estado atual do barramento ou fila (vazão, picos, retenção, consumidores)
  - nome: restricoes
    descricao: Restrições que a solução precisa respeitar (SLAs, orçamento, requisitos de não perda de dados)
---

# Decisão de estratégia de backpressure

## Objetivo

Apoiar a decisão sobre como segurar a sobrecarga em um barramento ou fila. O prompt dimensiona o problema com os números do cenário, compara pelo menos três estratégias (prós, contras, custo, risco de perda e atendimento às restrições) e só então recomenda.

## Quando usar

- Quando um produtor pode enviar mais do que o sistema entrega e a solução tem custo alto ou é difícil de reverter.
- Quando é preciso registrar o raciocínio da escolha, e não só a recomendação.

## Como usar

Descreva o sistema em `{{estado_atual}}` (vazão, picos, retenção, consumidores) e as regras em `{{restricoes}}` (SLAs, orçamento, requisito de não perder dados).

## Exemplo

Entrada: o cenário do Relay (180k msgs/s sustentado, pico de 320k msgs/s por 25 min, SLA de 60s para o alerting do Sentinel e perda de telemetry inaceitável).

Em síntese, a saída calculou um excedente de 140k msgs/s, cerca de 210M de mensagens acumuladas e ~19 min de atraso, e recomendou a combinação de prioridade para o Sentinel, isolamento por tenant e autoscaling com teto. A saída completa está em [`checkpoint_04/execucao.md`](../../checkpoint_04/execucao.md).

## Limitações

- As contas dependem dos dados informados. Quando falta um dado (tamanho da mensagem, por exemplo), o modelo usa uma premissa e deve declará-la.
- A saída é longa. Para decisão rápida, peça um resumo executivo no topo.
- A recomendação é apoio à decisão, não a decisão. Os números precisam ser conferidos por quem conhece o sistema.
