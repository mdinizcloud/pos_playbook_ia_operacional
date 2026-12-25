# Checkpoint 03 — Curadoria

**Técnica:** raciocínio guiado por passos (linha do tempo, cadeia causal, causa x consequência, limites da análise, ação), com saída em seções fixas. Obriguei o modelo a citar a evidência de cada elo da cadeia e a escrever o que os dados não permitem concluir, para não ficar só listando sintomas nem fabricar certeza.

**O que refinei:** nada além da primeira versão. Ela já separou causa de consequência e deixou claro que a relação entre o reindex e o pico de indexação é uma hipótese. A saída não é perfeita: tem um erro de digitação ("rejeições") e a parte de ações é longa. Deixei assim e vou usar a rubrica do Checkpoint 09 para medir a qualidade.

**O que sanitizaria antes de mandar a um modelo externo (num caso real):** nomes de nó (`cerebro-node-3`), nomes de índice (`logs-2026.05`) e IDs de tarefa (`88123`), hostnames e IPs internos, o caminho do repositório de infra e qualquer nome de tenant ou cliente que apareça nos logs. Eu trocaria por identificadores genéricos (`node-A`, `indice-1`) e não enviaria nenhum segredo de configuração, só os parâmetros que importam para a análise. Também checaria a política de retenção e treinamento do provedor, ou usaria um modelo dentro da própria infraestrutura quando o dado fosse sensível.
