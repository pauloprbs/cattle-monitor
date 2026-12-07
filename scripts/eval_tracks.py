"""E09: suavização ao longo da trilha + limiar da etapa 2 ajustado no val.

    python scripts/eval_tracks.py [--stage1 B_finetune_center] [--stage2 C_chew] [--seeds 1]

Trilhas: caixas do mesmo vídeo encadeadas por IoU entre segundos consecutivos
(behavior/tracks.py). As probabilidades das duas etapas são suavizadas pela média na
trilha (raio em segundos; "trilha" = trilha inteira). Raio e limiar são escolhidos
SÓ no val; o test é reportado para todas as opções por transparência.
Saída: results/tracks.md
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
from cattle_monitor.behavior.tracks import link_tracks, smooth  # noqa: E402
from cattle_monitor.behavior.two_stage import combine, tune_threshold  # noqa: E402

RADII = [0, 1, 2, None]


def rname(r) -> str:
    return "trilha" if r is None else ("sem" if r == 0 else f"±{r} s")


def f(x: float) -> str:
    return f"{x:.3f}".replace(".", ",")


def evaluate_seed(seed, args, cfg, rows, device) -> dict:
    """Para cada raio: macro-F1 val/test de etapa 1, duas etapas (0,5) e duas etapas (limiar do val)."""
    res, prep = cfg["results_dir"], cfg["data"]["prep_dir"]
    data = {}
    for split in ("val", "test"):
        rs = rows[split]
        data[split] = {
            "y": np.array([r["label"] for r in rs]),
            "track": link_tracks(rs, args.iou),
            "sec": np.array([r["sec"] for r in rs]),
            "p1": stage1_probs(res / f"{args.stage1}_s{seed}", rs, split, prep, device),
            "p2": None if args.stage1_only else stage2_probs(
                res / f"{args.stage2}_s{seed}", rs, split, prep, device, num_workers=args.num_workers),
        }
    out = {}
    for r in RADII:
        preds = {}
        for split, d in data.items():
            s1 = smooth(d["p1"], d["track"], d["sec"], r).argmax(1)
            p2 = None if d["p2"] is None else smooth(d["p2"], d["track"], d["sec"], r)
            preds[split] = (s1, p2)
        thr = 0.5 if args.stage1_only else tune_threshold(*preds["val"], data["val"]["y"])[0]
        row = {"threshold": thr}
        for split, (s1, p2) in preds.items():
            y = data[split]["y"]
            row[split] = {"etapa 1": M.compute(y, s1, CLASSES)}
            if p2 is not None:
                row[split]["duas etapas (0,5)"] = M.compute(y, combine(s1, p2, 0.5), CLASSES)
                row[split]["duas etapas (limiar val)"] = M.compute(y, combine(s1, p2, thr), CLASSES)
        out[r] = row
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--stage1", default="B_finetune_center")
    ap.add_argument("--stage2", default="C_chew")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--stage1-only", action="store_true", help="sem etapa 2 (ex.: sementes sem C_chew)")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    device = torch.device(args.device)
    allr = read_samples_csv(cfg["data"]["prep_dir"] / "samples.csv")
    rows = {s: [r for r in allr if r["split"] == s] for s in ("val", "test")}

    per_seed = {s: evaluate_seed(s, args, cfg, rows, device) for s in args.seeds}
    variants = ["etapa 1"] + ([] if args.stage1_only else ["duas etapas (0,5)", "duas etapas (limiar val)"])

    def mean(split, r, v, key="macro_f1"):
        return float(np.mean([per_seed[s][r][split][v][key] for s in args.seeds]))

    def std(split, r, v):
        vals = [per_seed[s][r][split][v]["macro_f1"] for s in args.seeds]
        return f" ± {f(float(np.std(vals, ddof=1)))}" if len(vals) > 1 else ""

    tr = link_tracks(rows["test"], args.iou)
    lens = np.bincount(tr)
    models = args.stage1 if args.stage1_only else f"{args.stage1} + {args.stage2}"
    lines = [f"# E09: suavização na trilha + limiar no val ({models}, sementes {args.seeds})",
             "", f"Trilhas no test (IoU > {args.iou:g}): {len(lens)}, comprimento médio {lens.mean():.1f}".replace(".", ",") + " s.",
             "", "## Macro-F1 por raio de suavização (val / test)", "",
             "| raio | limiar (val) | " + " | ".join(variants) + " |", "|---|---|" + "---|" * len(variants)]
    for r in RADII:
        thr = np.mean([per_seed[s][r]["threshold"] for s in args.seeds])
        lines.append(f"| {rname(r)} | {f(thr)} | " + " | ".join(
            f"{f(mean('val', r, v))} / {f(mean('test', r, v))}" for v in variants) + " |")

    # Configuração final escolhida só pelo val.
    lines += ["", "## Escolha pelo val, resultado no test", "",
              "| variante | raio | acurácia | macro-F1 | " + " | ".join(f"F1 {c}" for c in CLASSES) + " |",
              "|---|---|---|---|" + "---|" * len(CLASSES)]
    base = ("etapa 1 (sem suavização)", "etapa 1", 0)
    choices = [base] + [(f"{v} + melhor raio", v, max(RADII, key=lambda r: mean("val", r, v))) for v in variants]
    for name, v, r in choices:
        pc = " | ".join(f(float(np.mean([per_seed[s][r]["test"][v]["per_class"][c]["f1"]
                                          for s in args.seeds]))) for c in CLASSES)
        lines.append(f"| {name} | {rname(r)} | {f(mean('test', r, v, 'accuracy'))} | {f(mean('test', r, v))}{std('test', r, v)} | {pc} |")

    best_r = max(RADII, key=lambda r: mean("val", r, "etapa 1"))
    lines += ["", f"Ganho da suavização ({rname(best_r)}) na etapa 1, por semente (test): " + ", ".join(
        f"s{s} {f(per_seed[s][0]['test']['etapa 1']['macro_f1'])} → "
        f"{f(per_seed[s][best_r]['test']['etapa 1']['macro_f1'])}" for s in args.seeds) + "."]
    out = cfg["results_dir"] / (f"tracks_stage1_{args.stage1}.md" if args.stage1_only else "tracks.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
