"""Junta as métricas dos runs em results/comparison.md.

    python scripts/compare_baselines.py [--runs A_frozen B_finetune]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--runs", nargs="+", default=["A_frozen", "B_finetune"])
    args = ap.parse_args()
    results = load_config(args.config)["results_dir"]
    runs = {r: json.loads((results / r / "metrics.json").read_text(encoding="utf-8")) for r in args.runs}

    classes = next(iter(runs.values()))["classes"]
    head = "| métrica (test) | " + " | ".join(runs) + " |"
    lines = ["# Comportamento no CBVD-5: baselines", "", head, "|---" * (len(runs) + 1) + "|"]
    for key, label in [("accuracy", "acurácia"), ("macro_f1", "macro-F1"), ("val_macro_f1", "macro-F1 (val)")]:
        lines.append(f"| {label} | " + " | ".join(f"{m[key]:.3f}" for m in runs.values()) + " |")
    for c in classes:
        lines.append(f"| F1 {c} | " + " | ".join(f"{m['per_class'][c]['f1']:.3f}" for m in runs.values()) + " |")
    lines.append("| melhor época | " + " | ".join(str(m["best_epoch"]) for m in runs.values()) + " |")
    lines.append("| tempo de treino (s) | " + " | ".join(str(m["train_time_s"]) for m in runs.values()) + " |")
    lines.append("| parâmetros treináveis | " + " | ".join(f"{m['trainable_params']:,}" for m in runs.values()) + " |")
    for r, m in runs.items():
        lines += ["", f"## {r}", "", M.markdown_table(m), "", "Matriz de confusão (linhas = real):", "",
                  M.confusion_markdown(m)]
    out = results / "comparison.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
