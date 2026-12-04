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
import csv
import sys
from pathlib import Path

import numpy as np
import torch
import yaml
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import CLASSES, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.data import StripDataset  # noqa: E402
from cattle_monitor.behavior.model import CNNLSTM  # noqa: E402
from cattle_monitor.behavior.training import predict_proba  # noqa: E402
from cattle_monitor.behavior.two_stage import combine, oracle  # noqa: E402


def stage1_predictions(run_dir: Path, test_rows: list[dict], cfg: dict, device, batch_size: int) -> np.ndarray:
    cache = run_dir / "predictions_test.csv"
    if cache.is_file():
        with cache.open(newline="") as fh:
            pred = {int(r["sample_id"]): int(r["pred"]) for r in csv.DictReader(fh)}
        return np.array([pred[int(r["sample_id"])] for r in test_rows])
    rcfg = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    mc = rcfg["model"]
    model = CNNLSTM(len(CLASSES), mc["lstm_hidden"], mc["lstm_layers"], mc["dropout"],
                    trainable_layers=rcfg["finetune"]["trainable_layers"], pretrained=False)
    model.load_state_dict(torch.load(run_dir / "best.pt", map_location=device))
    model.to(device)
    window, crop = rcfg["clip"]["window"], rcfg["clip"]["crop"]
    ds = StripDataset(test_rows, cfg["data"]["prep_dir"] / f"clips_w{window}_c{crop}", window,
                      center_only=rcfg.get("temporal") == "center")
    use_bf16 = device.type == "cuda" and torch.cuda.is_bf16_supported()
    probs = predict_proba(model, DataLoader(ds, batch_size=batch_size, num_workers=2), device, use_bf16)
    pred = probs.argmax(1)
    with cache.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "class", "pred"] + [f"p_{c}" for c in CLASSES])
        for r, p, pr in zip(test_rows, pred, probs):
            w.writerow([r["sample_id"], r["class"], int(p)] + [f"{x:.5f}" for x in pr])
    return pred


def stage2_probs(run_dir: Path, test_rows: list[dict]) -> np.ndarray:
    with (run_dir / "predictions_test.csv").open(newline="") as fh:
        p = {int(r["sample_id"]): float(r["p_ruminacao"]) for r in csv.DictReader(fh)}
    return np.array([p[int(r["sample_id"])] for r in test_rows])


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
    res, device = cfg["results_dir"], torch.device(args.device)
    test_rows = [r for r in read_samples_csv(cfg["data"]["prep_dir"] / "samples.csv") if r["split"] == "test"]
    y = np.array([r["label"] for r in test_rows])

    variants = {"etapa 1 sozinha": [], "duas etapas": [], "teto (etapa 2 perfeita)": []}
    for seed in args.seeds:
        s1 = stage1_predictions(res / f"{args.stage1}_s{seed}", test_rows, cfg, device, args.batch_size)
        final = combine(s1, stage2_probs(res / f"{args.stage2}_s{seed}", test_rows), args.threshold)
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
