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


