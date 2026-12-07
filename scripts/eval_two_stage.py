"""E08: avalia o pipeline de duas etapas nas 5 classes (test), semente a semente.

    python scripts/eval_two_stage.py [--stage1 B_finetune_center] [--stage2 C_chew] [--seeds 1 2 3]

Etapa 1: results/<stage1>_s<N>/best.pt (train_behavior.py --mode finetune --temporal center).
Etapa 2: results/<stage2>_s<N>/predictions_test.csv (train_chew.py).
As predições da etapa 1 no test são calculadas uma vez e guardadas em
results/<stage1>_s<N>/predictions_test.csv.
Saídas: results/two_stage.md e results/two_stage/<stage2>_s<N>/{metrics.json, confusion_matrix.csv}
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import CLASSES, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.predictions import stage1_probs, stage2_probs  # noqa: E402
from cattle_monitor.behavior.two_stage import combine, oracle  # noqa: E402


def fmt(vals) -> str:
    v = np.asarray(vals)
    return f"{v.mean():.3f} ± {v.std(ddof=1):.3f}".replace(".", ",") if len(v) > 1 else f"{v[0]:.3f}".replace(".", ",")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--stage1", default="B_finetune_center")
    ap.add_argument("--stage2", default="C_chew")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    res, device, prep = cfg["results_dir"], torch.device(args.device), cfg["data"]["prep_dir"]
    test_rows = [r for r in read_samples_csv(cfg["data"]["prep_dir"] / "samples.csv") if r["split"] == "test"]
    y = np.array([r["label"] for r in test_rows])

    variants = {"etapa 1 sozinha": [], "duas etapas": [], "teto (etapa 2 perfeita)": []}
    for seed in args.seeds:
        s1 = stage1_probs(res / f"{args.stage1}_s{seed}", test_rows, "test", prep, device, args.batch_size).argmax(1)
        final = combine(s1, stage2_probs(res / f"{args.stage2}_s{seed}", test_rows, "test", prep, device), args.threshold)
        for name, pred in (("etapa 1 sozinha", s1), ("duas etapas", final), ("teto (etapa 2 perfeita)", oracle(s1, y))):
            variants[name].append(M.compute(y, pred, CLASSES))
        m = variants["duas etapas"][-1]
        m["run"] = f"{args.stage1}_s{seed} + {args.stage2}_s{seed}"
        M.save(m, res / "two_stage" / f"{args.stage2}_s{seed}")
        print(f"semente {seed}: etapa 1 {variants['etapa 1 sozinha'][-1]['macro_f1']:.3f} -> "
              f"duas etapas {m['macro_f1']:.3f} (teto {variants['teto (etapa 2 perfeita)'][-1]['macro_f1']:.3f})")

    lines = [f"# Duas etapas: {args.stage1} + {args.stage2} (test, sementes {args.seeds})", "",
             "| variante | acurácia | macro-F1 | " + " | ".join(f"F1 {c}" for c in CLASSES) + " |",
             "|---|---|---|" + "---|" * len(CLASSES)]
    for name, ms in variants.items():
        lines.append(f"| {name} | {fmt([m['accuracy'] for m in ms])} | {fmt([m['macro_f1'] for m in ms])} | "
                     + " | ".join(fmt([m["per_class"][c]["f1"] for m in ms]) for c in CLASSES) + " |")
    total = np.sum([m["confusion_matrix"] for m in variants["duas etapas"]], axis=0)
    lines += ["", "Matriz de confusão das duas etapas, somada nas sementes (linhas = real):", "",
              "| real \\ predito | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
    lines += [f"| {c} | " + " | ".join(str(v) for v in row) + " |" for c, row in zip(CLASSES, total.tolist())]
    (res / "two_stage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
