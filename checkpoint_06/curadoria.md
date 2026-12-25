# Checkpoint 06 — Curadoria

**Técnica:** geração seguida de verificação e refino. O prompt de geração tem requisitos explícitos (só usar o mapa, sem regra vazia, `namespaceSelector` e `podSelector` no mesmo item, `protocol` nas portas, comentário em toda regra). Depois, pedi à IA que atuasse como revisor de segurança: levantar as perguntas de verificação, responder com evidência do YAML, listar defeitos e gerar a v2.

**O que a verificação apontou e como a v2 respondeu:**
- Ingress sem restrição de portas, porque o mapa não informa a porta do Sentinel. Não dá para corrigir sem inventar, então a v2 deixou o ponto aberto, com comentário no manifesto.
- O label `kubernetes.io/metadata.name` é uma premissa não documentada. A v2 registrou a premissa em comentário.
- O protocolo do DNS não estava no mapa. A v2 comentou que UDP e TCP foram liberados na porta 53 por padrão do DNS.
- O default-deny afeta todos os pods do namespace, a direção do fluxo com o Relay é ambígua e a cobertura da CNI e das pontas opostas não dá para verificar só pelo YAML. Ficaram na lista de pontos em aberto.

**Resultado:** a v1 já estava estruturalmente correta (sem seletor inventado e sem allow-all). Os dois YAMLs passam na validação do `kubeconform`. A v2 melhora a documentação e a rastreabilidade das premissas, mas não muda as regras, porque os pontos que faltam dependem de informação que só o dono do padrão tem. Não fiz v3, já que uma terceira rodada não resolveria as lacunas.
