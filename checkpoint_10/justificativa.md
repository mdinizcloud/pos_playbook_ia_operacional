# Checkpoint 10 — Estratégia de gate e justificativa

## Estratégia de gate (o que falha o build e por quê)

- **O que reprova:** qualquer assert determinístico (formato, seções obrigatórias, handle, portas, latência e custo) **ou** nota do juiz abaixo do corte. No `causa-raiz` o corte é `score ≥ 0,75` (nota total 6 de 8 e nenhum critério zerado). Nos outros prompts abertos, é `score ≥ 0,7`.
- **O que roda:** no pull request, só os prompts cuja pasta mudou (mais a suíte inteira se o workflow mudou). No push para a `main`, e manualmente, a suíte inteira.
- **Como trata a flutuação do juiz:** o juiz roda com `temperature: 0` e o corte tem margem em relação ao que o prompt costuma tirar (o gate de causa-raiz deu 1,0, 1,0, 0,875 e 0,875 em quatro execuções). Não há retry automático: quem vê um vermelho suspeito reroda o job.
- **Custo e chaves:** modelos rápidos e baratos (`deepseek-v4-flash-0731` para gerar, `qwen3.8-flash` só onde cabe), `--no-cache` e a chave nos secrets do repositório.
- **O que fica fora do gate:** a qualidade de saídas abertas que o juiz não mede bem, e a comparação com a versão anterior do prompt.

## Justificativa comparada

### 1. O que faz o build falhar

| Opção | O que se ganha | O que se perde |
|---|---|---|
| A) Só asserts determinísticos | Barato, rápido e sem flutuação: o mesmo prompt dá o mesmo resultado | Não pega qualidade. No Checkpoint 08, o Qwen copiou o limiar do exemplo na nota de triagem e todos os asserts de formato passaram |
| **B) Determinísticos + nota mínima do juiz (escolhida)** | Barra tanto o formato quebrado quanto a análise ruim. No Checkpoint 09 o juiz distinguiu as saídas boas das ruins nas 5 amostras | Cada execução gasta tokens do juiz (cerca de 6 mil por avaliação) e o juiz pode oscilar |
| C) Só o juiz | Um critério único e simples de explicar | Um juiz que flutua pode aprovar uma nota sem o formato obrigatório, e checar formato com LLM é caro e menos confiável que um `regex` |

Escolhi a B porque os dois tipos de falha apareceram nos meus testes. A parte determinística segura o que dá para provar, e o juiz só entra onde há julgamento.

### 2. Suíte inteira ou só os prompts alterados

| Opção | O que se ganha | O que se perde |
|---|---|---|
| A) Sempre a suíte inteira | Pega regressão indireta (por exemplo, uma mudança na rubrica que afeta outro prompt) | Gasta tokens e tempo à toa. A suíte tem cerca de 39 mil tokens de geração, mais o juiz (cerca de 6 mil por avaliação), a cada PR |
| B) Só os prompts alterados | Mais barato e rápido: o PR que barrei rodou 1 prompt de 8, em cerca de 45 s | Uma mudança fora da pasta do prompt (por exemplo, no workflow) pode afetar outros e passar sem teste |
| **C) Híbrido (escolhida)** | PR roda só o que mudou, e a `main` e as mudanças no workflow rodam tudo | O código de seleção do workflow é mais complexo, e uma regressão indireta só aparece depois do merge |

Escolhi o híbrido. Como cada prompt tem a própria pasta e o próprio config, a regressão indireta é rara, e a suíte inteira na `main` pega o que escapar. Com 8 prompts a diferença de custo é pequena, e passa a importar quando a biblioteca crescer.

### 3. Como lidar com a flutuação do juiz

| Opção | O que se ganha | O que se perde |
|---|---|---|
| A) Retry automático (rodar de novo se reprovar) | Elimina o vermelho por azar | Pode esconder um prompt que realmente piorou (reprova uma vez e passa na segunda), e dobra o custo quando reprova |
| B) Corte baixo (por exemplo, nota 5) | Quase não reprova por flutuação | Deixa passar análises com critério zerado ou fracas |
| **C) `temperature: 0` e corte com margem, sem retry (escolhida)** | Falha é sinal de verdade, e o custo fica previsível | Uma flutuação rara ainda pode reprovar, e a pessoa tem que rerodar o job na mão |

Escolhi a C. Prefiro um vermelho a mais, que me obriga a olhar o motivo, do que esconder uma regressão. O motivo de cada falha do juiz vem no comentário do PR.

### 4. Custo por pull request e onde ficam as chaves

| Opção | O que se ganha | O que se perde |
|---|---|---|
| A) Cache das respostas no CI | Pull requests seguintes saem quase de graça | O cache pode devolver uma saída antiga e mascarar uma regressão de modelo, e a execução deixa de medir latência de verdade |
| **B) Sem cache, modelos baratos e só o que mudou (escolhida)** | Mede latência e custo reais, e a execução custa poucos centavos | Cada PR paga as chamadas, sem desconto de reaproveitamento |
| C) Rodar só no merge | Custo mínimo | A regressão só aparece depois de entrar na `main`, e o gate deixa de ser um gate |

| Onde guardar a chave | O que se ganha | O que se perde |
|---|---|---|
| **A) Secret do repositório (escolhida)** | Simples, não aparece nos logs e não vai para o código | Qualquer workflow do repositório pode lê-la, e é uma chave de longa duração |
| B) Federação OIDC com um cofre | Credencial de curta duração, sem segredo guardado | Exige um cofre e um provedor que aceite esse tipo de autenticação, e eu não montei isso |
| C) Arquivo `.env` no repositório | Funciona em qualquer lugar | Vaza a chave, é a pior opção |

Para o secret ficar mais seguro, o workflow usa `pull_request` (e não `pull_request_target`), não roda o comentário em PR de fork e a chave só é lida no passo do `promptfoo eval`.

### 5. Action oficial ou CLI do promptfoo

| Opção | O que se ganha | O que se perde |
|---|---|---|
| A) `promptfoo/promptfoo-action` | Já faz a comparação antes e depois de um prompt editado e comenta no PR | Posta um link do visualizador do promptfoo (os resultados vão para um servidor externo), aceita um config por execução e eu teria que adaptar para o meu `config` por prompt |
| **B) CLI com `npx promptfoo eval` num job por prompt (escolhida)** | Controle total: um job por prompt, versão fixada (`0.121.17`), nenhum dado sai para fora e o código de saída (100) falha o build | Eu mesmo escrevo o resumo e o comentário no PR |
| C) Um script próprio chamando a API dos modelos | Nenhuma dependência do promptfoo | Reescrever asserts, juiz e relatório, que é o que o promptfoo já faz |

Usei a action como ponto de partida só para os gatilhos (`paths`) e o desenho geral, e escolhi a CLI pelos dados que não saem e por poder ter um job por prompt.

### 6. O que conta como regressão

| Opção | O que se ganha | O que se perde |
|---|---|---|
| **A) Limites absolutos: asserts e nota mínima (escolhida)** | Simples, e cada falha tem motivo claro (o PR que barrei mostra o assert que reprovou) | Um prompt que piora mas continua acima do corte passa |
| B) Comparar com a versão anterior (rodar base e head) | Pega queda relativa, mesmo acima do corte | Dobra o custo e o tempo, e a comparação de duas notas de juiz oscila |
| C) Comparar com saídas de referência salvas (*golden outputs*) | Detecta qualquer mudança de saída | Modelos não são determinísticos, então daria alarme falso o tempo todo |

Escolhi a A. Registro o limite: quem quiser pegar queda relativa pode acrescentar a B só para os prompts com juiz, que são os que têm nota contínua.

## O que descartei e por quê

- **Comparar base e head do prompt em todo PR:** descartei pelo custo, e o corte absoluto já pegou a regressão que provoquei.
- **Cache do `promptfoo` no CI:** descartei porque mascara regressão e esconde a latência real.
- **Rodar todos os modelos do Checkpoint 08 em todos os prompts:** o Qwen reprova no limite de 5 s nas saídas longas, então ele ficou só na `nota-de-triagem`. Um provedor que reprova sempre não serve de gate.
