# Catálogo de prompts

Coleção de prompts em Markdown organizados por categoria/área de domínio. Cada prompt vive em sua própria pasta, contendo o arquivo `prompt.md` (texto puro, pronto para copiar e colar) e um `README.md` com metadados, variáveis e exemplos de uso.

Este repositório faz parte do material dos projetos da pós-graduação em AIOps e Inteligência Artificial com Engenharia Cloud: [pos.veronez.io/pos-aiops](https://pos.veronez.io/pos-aiops/).

Convenções de estrutura, nomenclatura e manutenção estão em [`CLAUDE.md`](./CLAUDE.md).

## Como usar

1. Navegar até a categoria de interesse.
2. Abrir o `README.md` do prompt para entender objetivo, variáveis esperadas e limitações.
3. Copiar o conteúdo do `prompt.md` e substituir os placeholders `{{nome_variavel}}` pelos valores desejados.

## Adicionando um prompt

Use o slash command [`/catalogar`](./.claude/commands/catalogar.md) passando o texto do prompt como argumento. Ele analisa, propõe organização (categoria, slug, frontmatter) e, após sua aprovação, escreve os arquivos e atualiza os índices — sem commitar. Convenções completas em [`CLAUDE.md`](./CLAUDE.md).

## Categorias

### [Desenvolvimento](./desenvolvimento/)

Escrita, revisão e refatoração de código, design de APIs e arquitetura, debugging, testes e documentação técnica.

_Nenhum prompt cadastrado ainda._

### [DevOps](./devops/)

Pipelines de CI/CD, containers, orquestração, infraestrutura como código, observabilidade, SRE e segurança operacional.

- [triagem-de-pods](./devops/triagem-de-pods/) — Recebe um snapshot do Kubernetes e devolve a triagem dos pods problemáticos com causa provável e próxima ação.
- [nota-de-triagem](./devops/nota-de-triagem/) — Transforma um alerta cru do Sentinel em uma nota de triagem padronizada de 5 campos.
- [causa-raiz](./devops/causa-raiz/) — Cruza configuração, métricas e logs de um sistema e chega à causa-raiz de uma degradação, separando causa de consequência.
- [decisao-de-backpressure](./devops/decisao-de-backpressure/) — Compara estratégias de backpressure para um barramento ou fila sob sobrecarga e recomenda uma, pesando prós, contras e restrições.
- [migracao-forge-diagnostico](./devops/migracao-forge-diagnostico/) — Primeiro elo da cadeia de migração batch para event-driven, diagnostica o estado atual do pipeline, os acoplamentos e os riscos.
- [migracao-forge-plano](./devops/migracao-forge-plano/) — Segundo elo da cadeia, transforma o diagnóstico em um plano de migração incremental com critérios de avanço e de volta atrás.
- [migracao-forge-detalhamento](./devops/migracao-forge-detalhamento/) — Terceiro elo da cadeia, detalha cada etapa do plano em passos executáveis com verificação e reversão.
- [networkpolicy-sentinel](./devops/networkpolicy-sentinel/) — Recebe uma NetworkPolicy permissiva, as regras do padrão e o mapa de serviços e devolve a versão corrigida com default-deny.

### [Produtividade](./produtividade/)

Organização pessoal, gestão de tempo e tarefas, rotina, hábitos, foco e decisões sobre fluxo de trabalho individual.

_Nenhum prompt cadastrado ainda._

### [Finanças](./financas/)

Orçamento, investimentos, planejamento financeiro, impostos e apoio a decisões financeiras.

_Nenhum prompt cadastrado ainda._

### [Criação de Conteúdo](./criacao-conteudo/)

Roteiros, artigos, posts para redes sociais, material didático e copy de divulgação.

_Nenhum prompt cadastrado ainda._

<!--
Ao adicionar um prompt, substituir "Nenhum prompt cadastrado ainda" pela lista:

- [nome-do-prompt](./<slug-da-categoria>/<slug-do-prompt>/) — o que o prompt faz, em uma linha.
-->

## Contribuindo

Antes de adicionar ou alterar um prompt, revisar [`CLAUDE.md`](./CLAUDE.md) — a seção **Manutenção da documentação** lista todos os arquivos que precisam ser atualizados junto com a mudança (este índice incluso).
