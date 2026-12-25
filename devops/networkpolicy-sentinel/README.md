---
nome: NetworkPolicy endurecida do Sentinel
descricao: Recebe uma NetworkPolicy permissiva, as regras do padrão e o mapa de serviços e devolve a versão corrigida com default-deny
versao: 1.0.1
tags: [kubernetes, networkpolicy, seguranca, hardening]
inputs:
  - nome: manifesto_permissivo
    descricao: Manifesto de NetworkPolicy a ser corrigido (YAML)
  - nome: regras_padrao
    descricao: Regras do padrão de segurança que a política corrigida precisa seguir
  - nome: mapa_de_servicos
    descricao: Como cada serviço é identificado no cluster (namespace, labels e portas)
---

# NetworkPolicy endurecida do Sentinel

## Objetivo

Substituir uma NetworkPolicy permissiva (allow-all) por uma versão endurecida, seguindo as regras do padrão de segurança e usando só os namespaces, labels e portas do mapa de serviços. A saída tem o default-deny explícito, as liberações necessárias e comentário em toda regra.

## Quando usar

- Ao corrigir um manifesto barrado pela revisão de segurança.
- Como primeira versão, que deve passar por verificação e refino antes de ir para produção.

## Como usar

Preencha `{{manifesto_permissivo}}`, `{{regras_padrao}}` e `{{mapa_de_servicos}}`. Depois peça à IA que critique a própria saída com as perguntas de um revisor de segurança, como no checkpoint 06.

## Exemplo

Entrada: o manifesto `sentinel-allow` do checkpoint 06 com as regras do padrão e o mapa de serviços. A saída trouxe três NetworkPolicy (`default-deny-all`, `sentinel-allow-ingress` e `sentinel-allow-egress`), validadas com o `kubeconform`. As iterações v1 e v2 estão em [`checkpoint_06/execucao.md`](../../checkpoint_06/execucao.md).

## Limitações

- O mapa não informa a porta de entrada do Sentinel, então o ingress fica sem restrição de porta (ponto aberto).
- Não verifica se o cluster tem uma CNI que aplique NetworkPolicy nem se o default-deny afeta outros pods do namespace.
- Revisão humana de segurança continua necessária.
