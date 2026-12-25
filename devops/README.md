# DevOps

Prompts voltados a **infraestrutura, automação e operação** de sistemas: pipelines de CI/CD, containers, orquestração, provisionamento, observabilidade, confiabilidade e segurança operacional.

## Escopo

Entram aqui prompts relacionados a:

- Pipelines de CI/CD (GitHub Actions, GitLab CI, Jenkins etc.).
- Containers e orquestração (Docker, Kubernetes, Helm).
- Infraestrutura como código (Terraform, Pulumi, Ansible).
- Provedores de nuvem (AWS, GCP, Azure) e seus recursos.
- Observabilidade (logs, métricas, tracing, alertas, dashboards).
- Confiabilidade, SRE, postmortems e análise de incidentes.
- Segurança operacional (hardening, secrets, políticas de acesso).

## Fora de escopo

- Escrita de código de aplicação → usar `desenvolvimento/`.
- Conteúdo educacional sobre DevOps (aulas, artigos, vídeos) → usar `criacao-conteudo/`.

## Prompts

- [triagem-de-pods](./triagem-de-pods/) — Recebe um snapshot do Kubernetes e devolve a triagem dos pods problemáticos com causa provável e próxima ação.
- [nota-de-triagem](./nota-de-triagem/) — Transforma um alerta cru do Sentinel em uma nota de triagem padronizada de 5 campos.
- [causa-raiz](./causa-raiz/) — Cruza configuração, métricas e logs de um sistema e chega à causa-raiz de uma degradação, separando causa de consequência.
- [decisao-de-backpressure](./decisao-de-backpressure/) — Compara estratégias de backpressure para um barramento ou fila sob sobrecarga e recomenda uma, pesando prós, contras e restrições.
- [migracao-forge-diagnostico](./migracao-forge-diagnostico/) — Primeiro elo da cadeia de migração batch para event-driven, diagnostica o estado atual do pipeline, os acoplamentos e os riscos.
- [migracao-forge-plano](./migracao-forge-plano/) — Segundo elo da cadeia, transforma o diagnóstico em um plano de migração incremental com critérios de avanço e de volta atrás.
- [migracao-forge-detalhamento](./migracao-forge-detalhamento/) — Terceiro elo da cadeia, detalha cada etapa do plano em passos executáveis com verificação e reversão.
- [networkpolicy-sentinel](./networkpolicy-sentinel/) — Recebe uma NetworkPolicy permissiva, as regras do padrão e o mapa de serviços e devolve a versão corrigida com default-deny.
