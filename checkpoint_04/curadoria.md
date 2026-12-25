# Checkpoint 04 — Curadoria

**Técnica:** comparação estruturada de alternativas. O prompt pede para dimensionar o problema mostrando a conta, comparar pelo menos três estratégias numa tabela (prós, contras, custo, risco de perda e se atende às restrições) e só então recomendar, dizendo o que se perde. Isso evita a resposta única e força o raciocínio a aparecer. Não listei as quatro opções do enunciado dentro do prompt, para ele continuar reutilizável em outros cenários de fila.

**O que refinei:** a primeira versão já funcionou. O modelo fez a conta do excedente (140k msgs/s por 25 min, cerca de 210M de mensagens, lag de ~19 min), descartou o rate limiting por violar a regra de não perder telemetria e recomendou uma combinação de prioridade para o Sentinel, isolamento por tenant e autoscaling com teto. O ponto fraco é que a saída é longa; num uso real eu pediria um resumo executivo no topo.
