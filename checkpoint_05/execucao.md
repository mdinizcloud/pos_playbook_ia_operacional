# Checkpoint 05 — Execução

**Modelo:** Claude Sonnet, nos três elos.

**Por que esse modelo:** a cadeia gera textos longos e estruturados, e cada elo precisa respeitar o escopo do passo (diagnosticar sem planejar, planejar sem detalhar). O Sonnet segue bem esse tipo de restrição. Não usei provedor diferente aqui porque o Checkpoint 04 já usou Gemini. A latência não importa: é um trabalho de planejamento.

**Parâmetros:** o elo 1 recebe `estado_atual` e `requisitos_migracao` (o cenário do enunciado). O elo 2 recebe a saída do elo 1 em `diagnostico` e os mesmos `requisitos_migracao`. O elo 3 recebe a saída do elo 2 em `plano`.

<details>
<summary>estado_atual</summary>

```text
Forge hoje:
- ingestão: um job em cron acorda a cada 60min (o "forge-batch-ingest")
- transformação: 14 etapas de processamento encadeadas (em Spark), ~40min no total
- destino: grava em tabelas no data warehouse, particionadas por hora
- ponto frágil: se um lote falha, o próximo acumula o dobro de volume
- quem depende do Forge: Sentinel (lê as tabelas agregadas), Cerebro (indexa
  os eventos transformados) e os relatórios de billing da Pepper (rodam de madrugada)
```

</details>

<details>
<summary>requisitos_migracao</summary>

```text
O que a migração precisa garantir:
- consumir do Relay continuamente, processando em pequenos blocos no lugar do lote de 1h
- manter quem depende do Forge funcionando durante a transição
- nada de virada única (big-bang): a migração tem que ir em passos e poder voltar atrás
```

</details>

## Elo 1 — Diagnóstico

# Diagnóstico técnico: Forge (passo 1)

Base: apenas o que consta em `<estado_atual>` e `<requisitos_migracao>`. Itens marcados **(dedução)** são inferências, não fatos informados.

## Resumo do estado atual

O Forge é um pipeline batch horário: o cron `forge-batch-ingest` dispara a cada 60 min, 14 etapas Spark encadeadas rodam por ~40 min e o resultado é gravado em tabelas do data warehouse particionadas por hora. Três dependentes leem essa saída: Sentinel, Cerebro e os relatórios de billing da Pepper.

O que dificulta a migração:
- O contrato com os dependentes é implícito: formato das tabelas, partição horária e cadência de 1h. Mudar o consumo para o Relay em fluxo contínuo mexe nos três ao mesmo tempo.
- As 14 etapas são encadeadas, sem fronteiras de dados informadas entre elas.
- A recuperação de falhas é por acúmulo (o lote seguinte absorve o dobro), o que é uma semântica de batch que o modelo em blocos pequenos não reproduz.

## Fluxo e dependências

Fluxo: Relay → `forge-batch-ingest` (cron 60 min) → 14 etapas Spark (~40 min) → tabelas no DW particionadas por hora → dependentes.

| Dependente | Lê o quê | Expectativa de atualização (informada) | O que quebra ou degrada se mudar |
|---|---|---|---|
| **Sentinel** | Tabelas agregadas | Não informada. **(dedução)** Defasagem de até ~1h40 hoje (60 min de intervalo + ~40 min de processamento) | **Formato/esquema:** leitura quebra se colunas ou tipos das agregadas mudarem. **Latência:** tende a melhorar, mas se houver lógica que assume "partição fechada" ela pode ler dados parciais. **Particionamento:** consultas por hora deixam de funcionar se a partição mudar. |
| **Cerebro** | Eventos transformados (indexa) | Não informada | **Formato:** falha de indexação ou índice inconsistente se o esquema do evento mudar. **Latência/entrega:** em blocos pequenos podem surgir duplicatas ou reordenação, e a indexação precisa ser idempotente (**dedução**, depende de como o Cerebro faz upsert). **Particionamento:** se ele descobre dados novos por partição horária, deixa de ver dados novos. |
| **Relatórios de billing da Pepper** | Tabelas, de madrugada (não se sabe quais) | Execução noturna; frescor exigido não informado | **Formato:** erro ou número errado em cobrança. **Particionamento/completude:** o relatório pode ler partições incompletas ou reprocessadas, gerando divergência de valores. Impacto financeiro direto. |

Observação: Sentinel lê dados **agregados**, Cerebro lê eventos **transformados** (granularidade de evento). Isso indica saídas distintas, mas não se sabe em qual das 14 etapas cada uma é produzida.

## Pontos frágeis e riscos

| # | Item | Consequência | Gravidade |
|---|---|---|---|
| 1 | **Informado:** falha de lote faz o próximo acumular o dobro | O lote seguinte pode estourar os ~40 min de processamento e invadir a janela do próximo disparo. A falha tende a se propagar em cascata. | Alta |
| 2 | **(dedução)** Duração de ~40 min para 60 min de intervalo: folga de ~20 min | Qualquer lote com mais de 1,5x o volume normal ameaça a janela. O dobro por acúmulo já excede a janela se o tempo escalar linearmente. | Alta |
| 3 | **(dedução)** Cron sem mecanismo de coordenação informado | Pode haver execuções sobrepostas se um lote passar de 60 min, com risco de escrita concorrente nas mesmas partições. | Média |
| 4 | **(dedução)** 14 etapas encadeadas sem checkpoints informados | Falha em uma etapa tardia pode obrigar a reprocessar tudo. A migração parcial fica mais difícil sem pontos de corte claros. | Média |
| 5 | **(dedução)** Partição por hora combinada com reprocessamento | Se o reprocessamento sobrescrever partições, quem lê (Sentinel, Pepper) pode ver dados mudando. Se acrescentar, pode duplicar. Depende da idempotência, que não foi informada. | Alta |
| 6 | **(dedução)** Contrato implícito com os dependentes | Não há esquema ou SLA documentado nos dados. Mudanças podem quebrar consumidores sem aviso. | Alta |
| 7 | **(dedução)** Billing consome dados que podem estar incompletos em caso de lote falho ou atrasado | Risco de cobrança incorreta. A janela de madrugada ameniza, mas não elimina. | Alta |
| 8 | **(dedução)** Operar batch e streaming em paralelo na transição | Duplicidade de custo e risco de divergência entre as duas saídas, além de ser preciso reconciliá-las para poder voltar atrás. | Média |

## Etapas que podem ser migradas independentemente

Os dados não detalham o conteúdo das 14 etapas, então esta seção é parcialmente dedutiva.

**Podem mudar sem arrastar as demais (dedução):**
- **Ingestão (consumo do Relay):** a troca do cron pelo consumo contínuo pode ser isolada se a saída continuar pousando num formato que a primeira etapa de transformação aceite. Exige um adaptador que reagrupe os blocos na forma esperada.
- **Cada consumidor, individualmente:** como Sentinel, Cerebro e Pepper leem saídas separadas, cada um pode ser movido para uma fonte nova em momentos diferentes, desde que a saída antiga continue sendo mantida em paralelo (requisito de manter dependentes funcionando e poder voltar atrás).
- **Etapas sem estado e sem agregação entre eventos (dedução):** tendem a migrar para processamento em blocos sem mudança semântica.

**Precisam mudar juntas (dedução):**
- **Etapas com agregação, junção ou janela temporal:** dependem de ter o conjunto completo de uma hora. Em blocos pequenos mudam de natureza (precisam de estado, watermark, tratamento de dados atrasados). Devem migrar com a etapa que produz as tabelas agregadas do Sentinel.
- **Sequências encadeadas que compartilham dados intermediários:** se uma etapa lê o resultado da anterior em disco ou em memória, as duas têm de migrar juntas ou ganhar uma interface entre elas.
- **Escrita no DW e a partição horária:** enquanto os dependentes lerem por hora, a saída final precisa continuar materializando partições horárias, o que acopla o fim do pipeline ao contrato antigo.

## Lacunas de informação

**Dados e volume**
- Volume por hora (eventos e bytes), variação e picos. Sem isso, não dá para dimensionar blocos nem validar o risco de ~40 min com o dobro de carga.
- Taxa de eventos atrasados ou fora de ordem no Relay.

**Pipeline**
- O que cada uma das 14 etapas faz: quais têm estado, agregação ou junção, e quais são puramente por registro.
- Idempotência de cada etapa e da gravação no DW (sobrescreve ou acrescenta partição?).
- Onde há dados intermediários persistidos e se existem checkpoints.
- Se há controle de execução simultânea no cron e como o "dobro de volume" é determinado (por offset, por tempo?).
- Semântica de entrega do Relay: garantias (pelo menos uma vez, exatamente uma vez), retenção, capacidade de reler a partir de um offset.

**Dependentes**
- SLA ou expectativa de frescor de cada um (Sentinel e Cerebro em especial).
- Como cada um lê: por partição, por consulta, por varredura incremental? Quais tabelas e colunas exatamente.
- Se Cerebro tolera duplicatas e reordenação.
- Quais tabelas o billing da Pepper usa, a janela exata de execução e a tolerância a divergência.
- Se há outros leitores das tabelas além dos três citados.

**Operação**
- Esquemas atuais documentados ou testes de contrato.
- Mecanismo de observabilidade (alertas, métricas de atraso) e custo atual do cluster Spark.
- Como seria feita a reconciliação entre saída antiga e nova durante a operação em paralelo.

## Elo 2 — Plano de migração

## Estratégia

Migração incremental pelo padrão **strangler com execução paralela (shadow)**: o lote horário atual continua sendo a fonte oficial dos três dependentes enquanto uma trilha nova, em blocos pequenos, é construída ao lado, validada por reconciliação contra a saída antiga e só então assume a escrita das tabelas. Cada consumidor é movido separadamente, do menor para o maior impacto financeiro (Cerebro, Sentinel, billing da Pepper).

Isso atende aos requisitos porque:
- **Sem big-bang:** cada etapa tem critério de avanço e rollback próprios.
- **Dependentes protegidos:** o contrato implícito (esquema, partição horária, cadência) é preservado até o fim; a trilha nova materializa as mesmas partições horárias.
- **Reversível:** a saída antiga só é desligada depois de um período de estabilidade, e o cron permanece pronto para reativação.

As lacunas que bloqueiam o desenho (conteúdo das 14 etapas, idempotência, semântica do Relay, SLAs, leitores reais) viram a etapa inicial de investigação. Uma etapa de estabilização do lote atual vem antes, porque a falha em cascata (riscos 1–3) tornaria a comparação com a trilha nova pouco confiável.

## Etapas

1. **Levantamento das lacunas bloqueantes**
   - **Objetivo:** fechar as lacunas do diagnóstico que impedem o desenho: função, estado e idempotência das 14 etapas; onde há dados intermediários; volume por hora e picos; garantias, retenção e releitura por offset do Relay; como cada dependente lê (tabelas, colunas, partição); SLA de frescor; tolerância do Cerebro a duplicatas; tabelas e janela do billing; outros leitores do DW.
   - **O que muda e o que continua igual:** nada muda em produção. Só leitura, inspeção de código e logs de acesso ao DW.
   - **Dependentes afetados:** nenhum. Os três são consultados para confirmar uso e expectativas.
   - **Critério para avançar:** 14 etapas classificadas (sem estado / agregação-junção-janela / escrita); inventário de leitores completo; esquemas atuais documentados; Relay confirmado como capaz de reler por offset; SLA ou tolerância registrada por dependente.
   - **Como voltar atrás:** não se aplica (sem alteração).

2. **Estabilizar o lote atual e criar a linha de base**
   - **Objetivo:** reduzir os riscos 1, 2, 3 e 7 e obter a referência que será usada na comparação.
   - **O que muda e o que continua igual:** acrescentam-se trava contra execuções sobrepostas no cron, alertas de duração e atraso, métrica de volume por lote e marcação de partição completa/incompleta. A lógica das etapas e o formato das tabelas continuam iguais.
   - **Dependentes afetados:** todos, positivamente. A marcação de completude passa a permitir ao billing e ao Sentinel distinguir partição fechada de parcial, sem mudar o que já leem.
   - **Critério para avançar:** zero execuções sobrepostas em período de observação definido; alertas disparando em teste de falha; linha de base de duração e volume documentada; comportamento de reprocessamento (sobrescreve ou acrescenta) confirmado.
   - **Como voltar atrás:** remover trava e alertas por configuração; não altera dados.

3. **Contratos de dados e testes de contrato**
   - **Objetivo:** tornar explícito o contrato implícito (risco 6): esquema, partição horária e regras de completude por tabela consumida.
   - **O que muda e o que continua igual:** adicionam-se esquemas versionados e testes automáticos de contrato sobre as tabelas atuais. As tabelas não mudam.
   - **Dependentes afetados:** Sentinel, Cerebro e Pepper revisam e aprovam o contrato do que leem.
   - **Critério para avançar:** contrato aprovado pelos três; testes rodando a cada lote e passando; qualquer mudança de esquema passa a falhar o teste antes de chegar ao consumidor.
   - **Como voltar atrás:** desativar os testes; nenhuma dependência de produção.

4. **Isolar as fronteiras entre etapas (checkpoints)**
   - **Objetivo:** criar pontos de corte nas 14 etapas (risco 4), definindo interfaces persistidas entre as que forem migrar separadamente e tornando a escrita no DW idempotente por partição (risco 5).
   - **O que muda e o que continua igual:** as etapas passam a gravar saídas intermediárias com esquema definido e a escrita final fica idempotente. O resultado final deve ser idêntico ao atual.
   - **Dependentes afetados:** todos, pois a escrita final é tocada. Proteção: comparação de saída antes/depois em lotes reais, com o contrato da etapa 3 como verificação.
   - **Critério para avançar:** saída idêntica à anterior (contagens e checksums por partição) em número de lotes definido; reexecução do mesmo lote não gera duplicatas; tempo do lote sem regressão relevante.
   - **Como voltar atrás:** reverter para a versão anterior das etapas, mantida versionada; as tabelas finais têm o mesmo formato, então nenhum consumidor percebe.

5. **Ingestão contínua do Relay em paralelo (sombra)**
   - **Objetivo:** consumir o Relay de forma contínua e gravar numa área separada, sem alimentar nenhum dependente.
   - **O que muda e o que continua igual:** nasce um novo consumidor do Relay com grupo/offset próprio, gravando blocos pequenos em área de staging. O cron `forge-batch-ingest` e as tabelas oficiais continuam exatamente como estão.
   - **Dependentes afetados:** nenhum diretamente. Cuidado para não interferir no consumo atual do Relay (confirmado na etapa 1).
   - **Critério para avançar:** contagem de eventos do staging reconciliada com a ingestão do lote, por hora, dentro de tolerância definida; latência por bloco medida; tratamento de eventos atrasados e fora de ordem quantificado.
   - **Como voltar atrás:** parar o consumidor novo e apagar o staging; o fluxo de produção não depende dele.

6. **Migração das etapas sem estado para blocos pequenos (sombra)**
   - **Objetivo:** mover primeiro as etapas por registro, que mudam menos de semântica, usando as fronteiras da etapa 4.
   - **O que muda e o que continua igual:** essas etapas passam a rodar em blocos sobre o staging, gravando em área paralela. As etapas de agregação/junção continuam em lote.
   - **Dependentes afetados:** nenhum ainda, pois a saída é só sombra e comparada com a oficial.
   - **Critério para avançar:** saída das etapas migradas idêntica à do lote, por partição, em período de observação; custo e uso de recursos medidos (risco 8).
   - **Como voltar atrás:** desligar a trilha sombra; o lote segue sendo a fonte.

7. **Migração das etapas com estado, agregação e janela (sombra)**
   - **Objetivo:** mover as etapas que dependem da hora completa, incluindo as que geram as agregadas do Sentinel, com estado, watermark e política para dados atrasados.
   - **O que muda e o que continua igual:** introduz-se estado e janelas horárias fechadas por watermark; a saída final ainda materializa partições horárias no mesmo esquema. Continua sendo sombra.
   - **Dependentes afetados:** nenhum ainda. A reconciliação mede quanto a trilha nova diverge da oficial.
   - **Critério para avançar:** divergência de agregados abaixo da tolerância acordada com Sentinel e Pepper, e ausência de divergência nos eventos transformados do Cerebro (ou duplicatas tratadas por idempotência); definição de quando uma partição é considerada fechada.
   - **Como voltar atrás:** desligar a trilha sombra e descartar o estado; o lote continua oficial.

8. **Virada do Cerebro**
   - **Objetivo:** primeiro consumidor a ler da trilha nova, escolhido por ter menor impacto financeiro.
   - **O que muda e o que continua igual:** o Cerebro passa a indexar a partir da saída nova; Sentinel e Pepper continuam no lote. O lote segue rodando em paralelo.
   - **Dependentes afetados:** Cerebro. Protegido por idempotência no upsert (confirmada na etapa 1), comparação contínua do índice com o gerado pelo lote e alertas de duplicata.
   - **Critério para avançar:** índice equivalente ao de referência pelo período de observação; zero falhas de indexação; frescor igual ou melhor que o atual.
   - **Como voltar atrás:** apontar o Cerebro de volta às tabelas do lote por configuração; reindexar se houver inconsistência.

9. **Virada do Sentinel**
   - **Objetivo:** mover o consumidor das tabelas agregadas.
   - **O que muda e o que continua igual:** Sentinel lê as agregadas da trilha nova, usando o marcador de partição fechada da etapa 2 para não ler dado parcial. Billing continua no lote.
   - **Dependentes afetados:** Sentinel. Protegido pelo contrato (etapa 3), pela reconciliação contínua e pelo marcador de completude.
   - **Critério para avançar:** consultas do Sentinel retornam resultados dentro da tolerância contra o lote; frescor medido e dentro do SLA; sem erros de leitura.
   - **Como voltar atrás:** reapontar o Sentinel para as tabelas do lote por configuração.

10. **Virada do billing da Pepper**
    - **Objetivo:** mover o consumidor de maior impacto financeiro por último, com mais evidência acumulada.
    - **O que muda e o que continua igual:** os relatórios noturnos passam a ler da trilha nova. Antes da virada definitiva, rodam pelo menos alguns ciclos noturnos com as duas fontes e comparação de valores.
    - **Dependentes afetados:** Pepper. Protegido por execução dupla com comparação de valores e por leitura apenas de partições marcadas como fechadas.
    - **Critério para avançar:** divergência de valores de cobrança igual a zero (ou dentro de tolerância aprovada formalmente pela Pepper) em ciclos noturnos consecutivos definidos.
    - **Como voltar atrás:** reapontar os relatórios para as tabelas do lote; o lote ainda está ativo, então os dados existem.

11. **Desligamento do lote**
    - **Objetivo:** aposentar o cron e as 14 etapas Spark em lote, eliminando o custo duplicado (risco 8).
    - **O que muda e o que continua igual:** o `forge-batch-ingest` é desativado, não removido; as tabelas e o contrato permanecem.
    - **Dependentes afetados:** os três, já na trilha nova. Proteção: período de estabilidade antes do desligamento e retenção de código e configuração do lote.
    - **Critério para avançar (encerramento):** período de estabilidade sem incidentes nos três dependentes; nenhum outro leitor dependente do lote (inventário da etapa 1).
    - **Como voltar atrás:** reativar o cron e reprocessar o intervalo necessário a partir do Relay, dentro da retenção confirmada na etapa 1.

## Riscos do plano

| Risco | Etapa em que aparece |
|---|---|
| Lacunas não fechadas levam a desenho errado (ex.: etapa com estado classificada como sem estado) | 1, 6, 7 |
| Relay com retenção curta ou sem releitura por offset inviabiliza reprocesso e rollback | 1, 5, 11 |
| Nova ingestão interferir no consumo atual do Relay | 5 |
| Mudança da escrita final alterar saída e afetar consumidores | 4 |
| Divergência de agregados por eventos atrasados ou fora de ordem | 5, 7 |
| Duplicatas ou reordenação no Cerebro | 8 |
| Leitura de partição incompleta por Sentinel ou billing | 2, 9, 10 |
| Divergência em valores de cobrança | 10 |
| Custo duplicado e divergência por operar as duas trilhas | 6 a 10 |
| Leitor desconhecido das tabelas quebra no desligamento | 1, 11 |
| Tolerância de divergência não acordada impede o critério de avanço | 7, 9, 10 |

## Ordem e dependências entre etapas

- A etapa 1 precede todas, porque as lacunas dela bloqueiam o desenho das etapas 4 a 10.
- A etapa 2 vem antes das comparações (5 a 10), pois a linha de base e a estabilidade do lote tornam a reconciliação confiável.
- A etapa 3 precede a 4, pois o contrato é a verificação de que a mudança na escrita não quebrou consumidores.
- A etapa 4 precede as etapas 6 e 7, pois migrar por partes exige fronteiras e escrita idempotente.
- A etapa 5 precede 6 e 7, pois ambas consomem o staging contínuo.
- A etapa 6 precede a 7, para ganhar experiência com blocos antes de lidar com estado e janelas.
- A etapa 7 precede as viradas 9 e 10, que dependem das agregadas; a virada 8 depende de pelo menos as etapas 6 e 7 por consumir os eventos transformados completos.
- A etapa 8 precede a 9, e a 9 precede a 10, para avançar do menor ao maior impacto financeiro.
- A etapa 11 só ocorre depois de 8, 9 e 10 estáveis e do inventário de leitores confirmar que não há outros dependentes.

## Elo 3 — Detalhamento executável

# Roteiro de execução da migração (strangler com execução paralela)

**Convenções deste roteiro**
- As etapas, a ordem e os critérios de avanço são os do plano. Este documento só detalha como executá-las.
- O plano não define períodos de observação, tolerâncias, número de lotes ou ciclos noturnos. Cada etapa os chama de "definido" ou "acordado". Eles devem ser fixados e registrados na etapa 1, e este roteiro usa `[a definir]` onde cabem.
- O plano não nomeia ferramentas de monitoramento, orquestração ou consulta ao DW. Quando um comando ou ferramenta aparece, é **exemplo** e deve ser trocado pelo equivalente do ambiente.

---

## Etapa 1 — Levantamento das lacunas bloqueantes

**Pré-requisitos**
- Acesso somente leitura ao código e à configuração das 14 etapas Spark e do cron `forge-batch-ingest`.
- Acesso de leitura à configuração do Relay e aos logs de acesso ao DW.
- Um contato de cada dependente (Cerebro, Sentinel, billing da Pepper) para confirmar uso e expectativas.

**Passos de execução**
1. Criar uma planilha (ou documento) de inventário das 14 etapas com colunas: entrada, saída, função, guarda estado?, é idempotente?, classificação (sem estado / agregação-junção-janela / escrita).
2. Para cada etapa, registrar onde ficam os dados intermediários, se existirem.
3. Medir o volume por hora e os picos em um período representativo `[a definir]`, a partir de logs ou métricas existentes.
4. Levantar no Relay: garantias de entrega, retenção e se é possível reler por offset. Validar a releitura por offset com uma leitura de teste que não afete o consumo atual.
5. Extrair dos logs de acesso ao DW a lista de leitores reais das tabelas e comparar com os três dependentes conhecidos.
6. Para cada dependente, documentar: tabelas e colunas lidas, partição usada, cadência de leitura e SLA de frescor ou tolerância.
7. Registrar a tolerância do Cerebro a duplicatas e se o upsert dele é idempotente.
8. Registrar as tabelas e a janela de leitura do billing da Pepper (relatórios noturnos).
9. Documentar os esquemas atuais das tabelas consumidas.
10. Definir e registrar os valores `[a definir]` dos critérios das etapas seguintes (períodos de observação, tolerâncias, número de lotes e de ciclos noturnos), com aprovação dos donos.
11. Revisar o documento com os donos dos três dependentes.

**Verificação**
- As 14 etapas estão classificadas, sem linhas vazias.
- O inventário de leitores está completo e cruzado com os logs de acesso.
- A releitura por offset do Relay foi confirmada por teste, com a retenção registrada em horas ou dias.
- Há SLA ou tolerância registrada por dependente.
- Não há comando único para isso. A verificação é a revisão do documento contra o critério de avanço da etapa.

**Reversão**
- Não se aplica, pois não há alteração em produção. Confirmar que nenhum recurso novo foi criado (nenhum consumidor novo no Relay, nenhuma tabela nova).

**Responsável sugerido:** engenharia de dados, com apoio de SRE (Relay e logs de acesso) e dos donos dos três dependentes.

**Informação ausente no plano:** qual é o DW e como extrair seus logs de acesso; como o Relay expõe retenção e offsets. Isso deve ser preenchido durante a execução.

---

## Etapa 2 — Estabilizar o lote atual e criar a linha de base

**Pré-requisitos**
- Etapa 1 concluída, com a confirmação de como o reprocessamento se comporta (ou plano para confirmá-lo aqui).
- Permissão para alterar a configuração do cron `forge-batch-ingest`.
- Mecanismo de alerta disponível (o plano não o nomeia).

**Passos de execução**
1. Antes de qualquer mudança, capturar duração, volume e atraso dos lotes recentes como estado "antes".
2. Adicionar trava contra execuções sobrepostas no cron (exemplo: lock exclusivo por execução). A lógica das etapas não muda.
3. Criar alertas de duração e de atraso do lote, com limiares derivados do passo 1.
4. Registrar métrica de volume por lote.
5. Implementar a marcação de partição completa/incompleta de forma aditiva, sem alterar o esquema que os dependentes já leem. O mecanismo concreto não está no plano e precisa ser decidido com Sentinel e Pepper.
6. Comunicar Sentinel e Pepper sobre o marcador e como interpretá-lo.
7. Provocar uma falha ou atraso controlado para testar os alertas (em ambiente de teste ou em janela combinada).
8. Observar os lotes pelo período `[a definir]` e confirmar o comportamento de reprocessamento (sobrescreve ou acrescenta).
9. Documentar a linha de base de duração e volume.

**Verificação**
- Execuções sobrepostas no período de observação: **0** (contar execuções do cron com intervalos de tempo que se cruzam).
- Os alertas disparam no teste de falha.
- A linha de base está documentada.
- As tabelas oficiais mantêm esquema e conteúdo (comparar contagem e esquema antes/depois).

**Reversão**
1. Remover a trava e os alertas por configuração.
2. Remover o marcador de partição, se ele for artefato separado.
3. Confirmar que o esquema e as contagens das tabelas são os do passo 1. Não há dados para restaurar.

**Responsável sugerido:** SRE (cron, alertas) e engenharia de dados (métricas e marcador).

---

## Etapa 3 — Contratos de dados e testes de contrato

**Pré-requisitos**
- Etapa 1 concluída (esquemas atuais e uso por dependente documentados).
- Etapa 2 concluída (regras de completude disponíveis).

**Passos de execução**
1. Para cada tabela consumida, escrever o contrato: colunas e tipos, partição horária, regra de completude (marcador da etapa 2) e cadência esperada.
2. Versionar os contratos em repositório.
3. Implementar testes automáticos que comparam cada tabela atual com seu contrato, executados a cada lote.
4. Rodar os testes contra as tabelas atuais e corrigir divergências no contrato (não nas tabelas).
5. Enviar o contrato a Sentinel, Cerebro e Pepper para revisão e aprovação formal.
6. Configurar para que mudança de esquema faça o teste falhar antes de chegar ao consumidor.

**Verificação**
- Aprovação registrada dos três.
- Testes executados e aprovados em todos os lotes do período `[a definir]`.
- Alteração de esquema simulada em ambiente de teste faz o teste falhar.

**Reversão**
- Desativar os testes de contrato. Como não há dependência de produção, confirmar que o lote continua rodando sem eles e que nenhuma tabela foi alterada.

**Responsável sugerido:** engenharia de dados, com aprovação dos donos de Sentinel, Cerebro e Pepper.

---

## Etapa 4 — Isolar as fronteiras entre etapas (checkpoints)

**Pré-requisitos**
- Etapa 3 em execução (o contrato é a verificação desta etapa).
- Classificação das 14 etapas e do estado de idempotência (etapa 1).
- Código das etapas versionado e com versão anterior marcada para rollback.

**Passos de execução**
1. Escolher, com base na classificação da etapa 1, onde serão os pontos de corte, priorizando as etapas que migrarão separadamente. Os pontos exatos dependem do inventário e não estão no plano.
2. Definir o esquema de cada saída intermediária e gravá-la de forma persistida.
3. Tornar a escrita final no DW idempotente por partição (a mecânica depende do DW, que o plano não especifica).
4. Marcar a versão atual das etapas como ponto de retorno antes de publicar a nova.
5. Executar o lote com a versão nova em lotes reais e comparar a saída final com a anterior: contagem e checksum por partição.
6. Reexecutar o mesmo lote e confirmar que não há duplicatas.
7. Comparar o tempo do lote com a linha de base da etapa 2.

**Verificação**
- Contagem e checksum por partição idênticos em N lotes `[a definir]`.
- Reexecução do mesmo lote mantém a contagem de linhas da partição inalterada.
- Testes de contrato (etapa 3) passando.
- Duração do lote sem regressão relevante frente à linha de base (limite `[a definir]`).

**Reversão**
1. Reimplantar a versão anterior das etapas.
2. Se a escrita idempotente tiver gerado artefatos extras, removê-los.
3. Executar um lote e confirmar contagem, checksum e testes de contrato iguais aos de antes. As tabelas têm o mesmo formato, então os consumidores não percebem a mudança.

**Responsável sugerido:** engenharia de dados.

---

## Etapa 5 — Ingestão contínua do Relay em paralelo (sombra)

**Pré-requisitos**
- Etapa 1: garantias, retenção e releitura por offset do Relay confirmadas; volume e picos conhecidos.
- Etapa 2: linha de base de volume por hora para reconciliar.
- Área de staging provisionada (local e tecnologia não definidos no plano).

**Passos de execução**
1. Definir grupo/offset próprios para o novo consumidor, separados do consumo atual do Relay.
2. Implementar o consumidor contínuo gravando blocos pequenos no staging, sem tocar nas tabelas oficiais.
3. Ativar o consumidor e acompanhar se o consumo atual do Relay permanece inalterado.
4. Reconciliar por hora: contagem de eventos do staging contra a ingestão do lote.
5. Medir a latência por bloco.
6. Quantificar eventos atrasados e fora de ordem.
7. Registrar a tolerância de reconciliação aprovada na etapa 1 e comparar os resultados contra ela.

**Verificação**
- Diferença horária de contagem dentro da tolerância durante o período `[a definir]`.
- Latência por bloco medida e registrada.
- Proporção de eventos atrasados e fora de ordem documentada.
- Consumo atual do Relay e `forge-batch-ingest` sem mudança de comportamento (comparar duração e volume com a linha de base).

**Reversão**
1. Parar o consumidor novo.
2. Apagar o staging.
3. Remover o grupo/offset novo do Relay, se possível.
4. Confirmar que o lote e o consumo atual do Relay seguem iguais à linha de base. A produção não depende do staging.

**Responsável sugerido:** engenharia de dados, com SRE para o Relay.

---

## Etapa 6 — Migração das etapas sem estado para blocos pequenos (sombra)

**Pré-requisitos**
- Etapa 4 concluída (fronteiras e esquemas intermediários).
- Etapa 5 concluída (staging contínuo reconciliado).
- Lista das etapas classificadas como sem estado (etapa 1), revisada antes de migrar. Uma etapa com estado classificada por engano como sem estado é um risco do plano.

**Passos de execução**
1. Confirmar a lista de etapas sem estado e revalidar a classificação com testes de reexecução.
2. Reimplementar essas etapas para rodar em blocos sobre o staging.
3. Gravar a saída em área paralela, nunca nas tabelas oficiais.
4. Manter as etapas de agregação/junção em lote.
5. Comparar, por partição, a saída em bloco com a saída do lote.
6. Medir custo e uso de recursos da trilha nova (risco 8) e registrar.
7. Investigar e corrigir cada divergência antes de seguir.

**Verificação**
- Saída idêntica à do lote por partição durante o período `[a definir]`.
- Custo e recursos medidos e documentados.
- Nenhum impacto nos dependentes (continuam lendo o lote).

**Reversão**
1. Desligar a trilha sombra das etapas migradas.
2. Limpar a área paralela, se desejado.
3. Confirmar que as tabelas oficiais e o lote estão inalterados.

**Responsável sugerido:** engenharia de dados.

---

## Etapa 7 — Migração das etapas com estado, agregação e janela (sombra)

**Pré-requisitos**
- Etapa 6 concluída e estável.
- Tolerância de divergência de agregados acordada com Sentinel e Pepper (etapa 1).
- Política para dados atrasados e definição de partição fechada discutidas com os donos.

**Passos de execução**
1. Definir a política de watermark e o tratamento de eventos atrasados, usando as medições da etapa 5.
2. Implementar as etapas com estado, agregação e janela, incluindo as que geram as agregadas do Sentinel.
3. Fechar janelas horárias por watermark e materializar partições no mesmo esquema oficial, em área sombra.
4. Definir e documentar quando uma partição é considerada fechada.
5. Reconciliar continuamente: agregados contra os do lote e eventos transformados do Cerebro.
6. Registrar divergências por causa (atraso, ordem, lógica) e corrigir.

**Verificação**
- Divergência de agregados abaixo da tolerância acordada no período `[a definir]`.
- Eventos transformados do Cerebro sem divergência, ou duplicatas tratadas por idempotência.
- Critério de partição fechada documentado e aprovado.

**Reversão**
1. Desligar a trilha sombra.
2. Descartar o estado e os dados da área sombra.
3. Confirmar que o lote continua como fonte oficial e sem alterações.

**Responsável sugerido:** engenharia de dados, com participação de Sentinel e Pepper para a tolerância.

**Informação ausente no plano:** qual mecanismo de estado e de watermark será usado. Isso depende de decisão técnica a ser tomada aqui, após a etapa 1.

---

## Etapa 8 — Virada do Cerebro

**Pré-requisitos**
- Etapas 6 e 7 concluídas (o Cerebro consome os eventos transformados completos).
- Idempotência do upsert do Cerebro confirmada (etapa 1).
- Alerta de duplicata configurado.
- Aprovação do dono do Cerebro para a janela da virada.

**Passos de execução**
1. Criar o alerta de duplicata e a comparação contínua do índice contra o gerado pelo lote.
2. Registrar o estado atual de configuração do Cerebro (para reversão).
3. Apontar o Cerebro para a saída nova por configuração.
4. Manter o lote rodando em paralelo.
5. Acompanhar indexação, duplicatas e frescor durante o período `[a definir]`.

**Verificação**
- Índice equivalente ao de referência (comparação contínua) durante todo o período.
- Zero falhas de indexação.
- Frescor igual ou melhor que o da etapa 1.
- Zero alertas de duplicata sem tratamento.

**Reversão**
1. Reapontar o Cerebro às tabelas do lote por configuração.
2. Reindexar se o índice estiver inconsistente.
3. Confirmar que o índice volta a ser equivalente ao de referência.

**Responsável sugerido:** engenharia de dados, com o dono do Cerebro.

---

## Etapa 9 — Virada do Sentinel

**Pré-requisitos**
- Etapa 7 concluída e estável.
- Etapa 8 estável.
- Marcador de partição fechada (etapa 2) disponível na trilha nova.
- Contrato do Sentinel (etapa 3) aprovado e SLA de frescor registrado (etapa 1).

**Passos de execução**
1. Registrar a configuração atual do Sentinel.
2. Executar consultas representativas do Sentinel contra o lote e a trilha nova e comparar os resultados.
3. Configurar o Sentinel para ler as agregadas da trilha nova, apenas de partições marcadas como fechadas.
4. Manter o billing no lote e a reconciliação contínua ativa.
5. Acompanhar o frescor e erros de leitura durante o período `[a definir]`.

**Verificação**
- Resultados das consultas dentro da tolerância acordada contra o lote.
- Frescor medido dentro do SLA registrado.
- Zero erros de leitura.
- Testes de contrato passando.

**Reversão**
1. Reapontar o Sentinel às tabelas do lote por configuração.
2. Confirmar que as consultas retornam os resultados da linha de base.

**Responsável sugerido:** engenharia de dados, com o dono do Sentinel.

---

## Etapa 10 — Virada do billing da Pepper

**Pré-requisitos**
- Etapas 8 e 9 estáveis.
- Tolerância de divergência de valores aprovada formalmente pela Pepper, ou zero (etapa 1).
- Tabelas e janela do billing documentadas (etapa 1).
- Definição de quantos ciclos noturnos consecutivos serão exigidos `[a definir]`.

**Passos de execução**
1. Registrar a configuração atual dos relatórios noturnos.
2. Rodar os relatórios nas duas fontes (lote e trilha nova) por pelo menos alguns ciclos noturnos, lendo só partições marcadas como fechadas.
3. Comparar os valores de cobrança entre as duas execuções e registrar cada diferença com sua causa.
4. Corrigir as divergências e repetir até atingir os ciclos consecutivos exigidos.
5. Obter a aprovação formal da Pepper para a virada definitiva.
6. Apontar os relatórios noturnos à trilha nova, mantendo o lote ativo.

**Verificação**
- Divergência de valores igual a zero (ou dentro da tolerância aprovada) em N ciclos noturnos consecutivos `[a definir]`.
- Aprovação da Pepper registrada.
- Relatórios concluídos dentro da janela noturna.

**Reversão**
1. Reapontar os relatórios às tabelas do lote por configuração (o lote ainda está ativo).
2. Rodar o relatório e conferir que os valores batem com os da linha de base.

**Responsável sugerido:** engenharia de dados, com o dono do billing da Pepper e quem responde pelo lado financeiro.

---

## Etapa 11 — Desligamento do lote

**Pré-requisitos**
- Etapas 8, 9 e 10 estáveis pelo período de estabilidade `[a definir]`, sem incidentes.
- Inventário da etapa 1 confirmando que nenhum outro leitor depende do lote.
- Retenção do Relay confirmada como suficiente para reprocessar o intervalo necessário.
- Código e configuração do lote preservados em repositório.

**Passos de execução**
1. Reconferir os logs de acesso ao DW para confirmar que nenhum leitor desconhecido usa as saídas do lote.
2. Reunir a aprovação dos três donos para o desligamento.
3. Registrar a configuração do cron e das 14 etapas Spark (para reativação).
4. Desativar o `forge-batch-ingest` (desativar, não remover). Manter tabelas e contrato.
5. Acompanhar os três dependentes por um período final `[a definir]`.
6. Registrar o fim do custo duplicado (risco 8).

**Verificação**
- Nenhum incidente nos três dependentes no período final.
- Os testes de contrato seguem passando na trilha nova.
- Nenhuma leitura de leitor desconhecido nas saídas do lote, e nenhum erro novo nos logs.
- Custo da trilha antiga zerado.

**Reversão**
1. Reativar o cron `forge-batch-ingest`.
2. Reprocessar o intervalo necessário a partir do Relay, dentro da retenção confirmada na etapa 1.
3. Conferir contagens e checksums das partições reprocessadas contra a trilha nova.

**Responsável sugerido:** SRE (cron) e engenharia de dados, com aprovação dos três donos.

---

## Lista de verificação final para declarar a migração concluída

- [ ] 14 etapas classificadas e inventário de leitores do DW completo (etapa 1).
- [ ] Relay com releitura por offset e retenção confirmadas (etapa 1).
- [ ] Todos os valores `[a definir]` (períodos, tolerâncias, número de lotes e ciclos) registrados e aprovados.
- [ ] Trava, alertas, métrica de volume e marcador de partição ativos, com zero execuções sobrepostas (etapa 2).
- [ ] Contratos aprovados pelos três dependentes e testes passando a cada lote (etapa 3).
- [ ] Escrita final idempotente, com saída idêntica à anterior (etapa 4).
- [ ] Ingestão contínua reconciliada com o lote dentro da tolerância (etapa 5).
- [ ] Etapas sem estado e com estado reproduzindo a saída oficial dentro da tolerância (etapas 6 e 7).
- [ ] Cerebro, Sentinel e Pepper lendo da trilha nova, cada um com os critérios de avanço atendidos e sem reversões pendentes (etapas 8 a 10).
- [ ] Divergência de valores de cobrança igual a zero, ou dentro da tolerância aprovada, em ciclos noturnos consecutivos (etapa 10).
- [ ] `forge-batch-ingest` desativado e preservado, sem incidentes no período de estabilidade (etapa 11).
- [ ] Caminho de reativação do cron e de reprocesso pelo Relay documentado e dentro da retenção.
- [ ] Custo duplicado eliminado e documentação final entregue ao time.
