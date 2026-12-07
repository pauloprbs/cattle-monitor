"""E14: avaliação da validação cruzada por blocos de vídeo (etapa 1, com e sem média na trilha).

    python scripts/eval_cv.py --runs B_finetune_efficientnet_v2_s_center B_finetune_center [--k 5] [--seed 1]

Para cada run (prefixo) e fold f, lê results/<run>_cv<k>f<f>_s<seed>/ (train_behavior.py --cv-fold f).
O raio da média na trilha é escolhido no val de cada fold. Reporta média ± dp entre folds e o
macro-F1 agregado (predições de test de todos os folds juntas: cada vídeo uma vez).
Saída: results/cv<k>.md
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import CLASSES, apply_cv_split, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.predictions import stage1_probs  # noqa: E402
from cattle_monitor.behavior.tracks import link_tracks, smooth  # noqa: E402

RADII = [0, 1, 2, None]
RUM, LYING = CLASSES.index("ruminacao"), CLASSES.index("deitado")


def f(x: float) -> str:
    return f"{x:.3f}".replace(".", ",")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    res, prep, device = cfg["results_dir"], cfg["data"]["prep_dir"], torch.device(args.device)
    sc = cfg["split"]
    base = read_samples_csv(prep / "samples.csv")

    lines = [f"# E14: validação cruzada por blocos de vídeo ({args.k} folds, semente {args.seed})", ""]
    # Composição de cada fold de test (o desvio de prior varia entre folds?).
    lines += ["| fold | vídeos test | amostras test | P(ruminação \\| deitada) no test |", "|---|---|---|---|"]
    folds = [apply_cv_split(base, sc["block_size"], args.k, k, sc["fractions"][1], sc["seed"]) for k in range(args.k)]
    for k, rows in enumerate(folds):
        te = [r for r in rows if r["split"] == "test"]
        lying = [r for r in te if r["label"] in (RUM, LYING)]
        lines.append(f"| {k} | {len({r['video_id'] for r in te})} | {len(te)} | "
                     f"{f(np.mean([r['label'] == RUM for r in lying]))} |")

    summary = []
    for run in args.runs:
        per_fold = {"sem": [], "trilha (raio do val)": []}
        pooled = {"sem": ([], []), "trilha (raio do val)": ([], [])}
        radii = []
        for k, rows in enumerate(folds):
            rdir = res / f"{run}_cv{args.k}f{k}_s{args.seed}"
            data = {}
            for split in ("val", "test"):
                rs = [r for r in rows if r["split"] == split]
                data[split] = (np.array([r["label"] for r in rs]), stage1_probs(rdir, rs, split, prep, device),
                               link_tracks(rs), np.array([r["sec"] for r in rs]))
            yv, pv, tv, sv = data["val"]
            best_r = max(RADII, key=lambda r: M.compute(yv, smooth(pv, tv, sv, r).argmax(1), CLASSES)["macro_f1"])
            radii.append(best_r)
            yt, pt, tt, st = data["test"]
            for name, pred in (("sem", pt.argmax(1)), ("trilha (raio do val)", smooth(pt, tt, st, best_r).argmax(1))):
                per_fold[name].append(M.compute(yt, pred, CLASSES))
                pooled[name][0].append(yt)
                pooled[name][1].append(pred)
        lines += ["", f"## {run}", "",
                  "Raio escolhido no val por fold: " + ", ".join("trilha" if r is None else str(r) for r in radii) + ".",
                  "", "| variante | " + " | ".join(f"fold {k}" for k in range(args.k)) +
                  " | média ± dp | agregado | acurácia agregada | " + " | ".join(f"F1 {c}" for c in CLASSES) + " |",
                  "|---|" + "---|" * (args.k + 3 + len(CLASSES))]
        for name, ms in per_fold.items():
            v = np.array([m["macro_f1"] for m in ms])
            agg = M.compute(np.concatenate(pooled[name][0]), np.concatenate(pooled[name][1]), CLASSES)
            lines.append(f"| {name} | " + " | ".join(f(x) for x in v) + f" | {f(v.mean())} ± {f(v.std(ddof=1))} | "
                         f"{f(agg['macro_f1'])} | {f(agg['accuracy'])} | "
                         + " | ".join(f(agg["per_class"][c]["f1"]) for c in CLASSES) + " |")
            summary.append((run, name, v.mean(), v.std(ddof=1), agg["macro_f1"], agg["accuracy"]))

    lines += ["", "## Resumo", "", "| etapa 1 | variante | macro-F1 (média ± dp dos folds) | macro-F1 agregado | acurácia agregada |",
              "|---|---|---|---|---|"]
    lines += [f"| {r} | {n} | {f(m)} ± {f(s)} | {f(a)} | {f(acc)} |" for r, n, m, s, a, acc in summary]
    out = res / f"cv{args.k}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
