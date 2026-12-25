# Checkpoint 02 — Curadoria

**Técnica:** *few-shot*. Coloquei no prompt os três exemplos de nota do padrão do time e deixei só o alerta como parâmetro. Preferi isso a só descrever o formato porque os exemplos mostram o tamanho, o tom e o jeito de escrever cada campo, e a descrição sozinha costuma deixar os rótulos e o comprimento variarem de uma nota para outra.

**O que refinei:** o Sentinel não aparece em nenhum exemplo, então o modelo não teria como saber o handle do time dele. Acrescentei uma regra (`@nome-do-sistema-core` para sistemas fora da lista) e, na Entrada 1, ele gerou `@sentinel-core`. Isso é uma suposição minha e fica registrado como limitação no README do prompt. Também limitei a nota a 8 linhas e proibi inventar dados que não estão no alerta. Na primeira tentativa de execução o terminal cortou o prompt ao colar; repeti colando o texto inteiro de uma vez.
