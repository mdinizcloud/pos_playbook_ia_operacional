# Checkpoint 01 — Curadoria

**Técnica:** papel de SRE sênior, tarefa em passos numerados e formato de saída fixo (um bloco por pod, com estado, causa provável e ação). Os dados entram dentro de uma tag `<snapshot>`, para o modelo separar a instrução do dado.

**O que refinei:** a primeira versão já acertou as três entradas, mas na Entrada 1 o modelo especulou sobre o pod saudável (levantou a hipótese de que a versão da imagem fosse diferente, sem nenhuma evidência no snapshot) e listou os pods saudáveis com comentários. Acrescentei a regra de não levantar hipótese sobre pod saudável (ou marcá-la como "hipótese a verificar") e pedi uma única linha para os saudáveis. Rodei de novo e as três saídas ficaram dentro do esperado, inclusive a Entrada 3, em que ele diz que não há nada problemático.
