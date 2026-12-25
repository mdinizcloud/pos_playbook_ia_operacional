#!/usr/bin/env python3
"""Resume os JSONs gravados pelo promptfoo (um por prompt) em uma tabela Markdown."""
import glob
import json
import os
import sys

pasta = sys.argv[1] if len(sys.argv) > 1 else "."
linhas = ["| Prompt | Testes | Aprovados | Reprovados | Resultado |", "|---|---:|---:|---:|---|"]
detalhes = []
reprovou = False

for arq in sorted(glob.glob(os.path.join(pasta, "**", "resultado-*.json"), recursive=True)):
    nome = os.path.basename(arq)[len("resultado-"):-len(".json")]
    resultados = json.load(open(arq))["results"]["results"]
    ok = sum(1 for r in resultados if r["success"])
    ruins = [r for r in resultados if not r["success"]]
    reprovou = reprovou or bool(ruins)
    linhas.append(f"| `{nome}` | {len(resultados)} | {ok} | {len(ruins)} | {'✅ passou' if not ruins else '❌ falhou'} |")
    for r in ruins:
        motivos = [
            f"{c['assertion']['type']}: {c['reason'][:160]}".replace("\n", " ")
            for c in r["gradingResult"]["componentResults"]
            if not c["pass"]
        ]
        detalhes.append(f"- `{nome}` / {r['testCase'].get('description', '')} / {r['provider']['label']}: " + "; ".join(motivos))

saida = "### Avaliação dos prompts\n\n" + "\n".join(linhas) + "\n"
if detalhes:
    saida += "\n**Falhas:**\n\n" + "\n".join(detalhes) + "\n"
print(saida)

