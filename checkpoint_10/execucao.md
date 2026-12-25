# Checkpoint 10 — Execução

## O pipeline

O workflow está em [`.github/workflows/avaliacao-prompts.yml`](../.github/workflows/avaliacao-prompts.yml) (e o script que monta o resumo em [`.github/scripts/resumo.py`](../.github/scripts/resumo.py)). Todos os 8 prompts da biblioteca têm um `promptfooconfig.yaml` na própria pasta:

| Prompt | Tipo de teste |
|---|---|
| `nota-de-triagem`, `triagem-de-pods`, `networkpolicy-sentinel` | determinístico (formato, conteúdo, latência e custo), Checkpoint 08 |
| `causa-raiz` | juiz LLM com a rubrica de 4 critérios, Checkpoint 09 |
| `decisao-de-backpressure`, `migracao-forge-diagnostico`, `migracao-forge-plano`, `migracao-forge-detalhamento` | seções obrigatórias (determinístico) e juiz LLM com critérios do cenário |

Como o pipeline funciona:

1. **Quando roda:** em todo pull request e em todo push na `main` que mexa em `devops/**` ou no próprio workflow, e também manualmente (`workflow_dispatch`).
2. **O que roda:** no pull request, só os prompts cuja pasta mudou. Se o workflow mudou, ou no push para a `main`, roda os 8.
3. **Como falha:** cada prompt é um job. Se qualquer assert determinístico reprovar, ou o juiz der nota abaixo do corte, o `promptfoo eval` sai com código 100 e o job (e o build) falha.
4. **Resultado:** cada job grava o JSON como artefato e um resumo na página da execução. No pull request, um job final comenta a tabela com os prompts aprovados e as falhas.
5. **Chaves:** a `DASHSCOPE_API_KEY` fica nos secrets do repositório e só é lida pelo passo do `promptfoo eval`. O comentário no PR não roda em PR de fork, que não recebe secrets.

## Evidência 1 — execução com sucesso (suíte inteira)

Execução manual na `main`: https://github.com/mdinizcloud/pos_playbook_ia_operacional/actions/runs/51795984443. Os 8 prompts passaram.

```text
echo "Prompts a avaliar: $json"
Prompts a avaliar: ["causa-raiz","decisao-de-backpressure","migracao-forge-detalhamento","migracao-forge-diagnostico","migracao-forge-plano","networkpolicy-sentinel","nota-de-triagem","triagem-de-pods"]
Results:
  ✓ 1 passed (100%)
  0 failed (0%)
Results:
  ✓ 1 passed (100%)
  0 failed (0%)
Results:
  ✓ 1 passed (100%)
  0 failed (0%)
Results:
  ✓ 6 passed (100%)
  0 failed (0%)
Results:
  ✓ 1 passed (100%)
  0 failed (0%)
Results:
  ✓ 1 passed (100%)
  0 failed (0%)
Results:
  ✓ 1 passed (100%)
  0 failed (0%)
Results:
  ✓ 3 passed (100%)
  0 failed (0%)
```

## Evidência 2 — falha provocada por um prompt regredido

Abri o pull request [#1](https://github.com/mdinizcloud/pos_playbook_ia_operacional/pull/1) (fechado sem merge) que "simplificava" o prompt `nota-de-triagem`, tirando o handle `@time` do campo `ESCALAR PARA` dos exemplos e as regras. Execução: https://github.com/mdinizcloud/pos_playbook_ia_operacional/actions/runs/51796268791. O pipeline rodou só o prompt alterado (1 dos 8) e o build falhou:

```text
Results:
  0 passed (0%)
  ✗ 6 failed (100%)
  0 errors (0%)
Duration: 4s (concurrency: 4)
##[error]Process completed with exit code 100.
```

Comentário que o pipeline postou no pull request:

### Avaliação dos prompts

| Prompt | Testes | Aprovados | Reprovados | Resultado |
|---|---:|---:|---:|---|
| `nota-de-triagem` | 6 | 0 | 6 | ❌ falhou |

**Falhas:**

- `nota-de-triagem` / Alerta 1 - Sentinel autoscaler no máximo / deepseek-v4-flash-0731 (DeepSeek): regex: Expected output to match regex "ESCALAR PARA:.*@\w+"
- `nota-de-triagem` / Alerta 1 - Sentinel autoscaler no máximo / qwen3.8-flash (Alibaba): regex: Expected output to match regex "ESCALAR PARA:.*@\w+"
- `nota-de-triagem` / Alerta 2 - Relay rejeitando ingestão / deepseek-v4-flash-0731 (DeepSeek): regex: Expected output to match regex "ESCALAR PARA:.*@\w+"
- `nota-de-triagem` / Alerta 2 - Relay rejeitando ingestão / qwen3.8-flash (Alibaba): regex: Expected output to match regex "ESCALAR PARA:.*@\w+"
- `nota-de-triagem` / Alerta 3 - Forge com lag de consumer / deepseek-v4-flash-0731 (DeepSeek): regex: Expected output to match regex "ESCALAR PARA:.*@\w+"
- `nota-de-triagem` / Alerta 3 - Forge com lag de consumer / qwen3.8-flash (Alibaba): regex: Expected output to match regex "ESCALAR PARA:.*@\w+"
