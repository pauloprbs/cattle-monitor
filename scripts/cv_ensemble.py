"""E14/E15: ensemble (média das probabilidades) de etapas 1 na validação cruzada.

    python scripts/cv_ensemble.py [--runs A B [C ...]] [--weights 1 0.7 0.5]

Com 2 runs, --weights é o peso do primeiro; com 3 ou mais, média simples (pesos iguais).

Usa as predições dos folds de eval_cv.py (results/<run>_cv<k>f<f>_s<seed>/). Raio da média na
trilha escolhido no val de cada fold; o peso é reportado para todas as opções (0,5 = média simples,
a opção que não depende do test).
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--runs", nargs="+", default=["B_finetune_efficientnet_v2_s_center", "B_finetune_center"])
    ap.add_argument("--weights", type=float, nargs="+", default=[1.0, 0.7, 0.5], help="peso do primeiro run")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    prep, res, sc = cfg["data"]["prep_dir"], cfg["results_dir"], cfg["split"]
    base = read_samples_csv(prep / "samples.csv")
    device = torch.device(args.device)
    folds = [apply_cv_split(base, sc["block_size"], args.k, k, sc["fractions"][1], sc["seed"]) for k in range(args.k)]
    weight_sets = [[w, 1 - w] for w in args.weights] if len(args.runs) == 2 else [[1 / len(args.runs)] * len(args.runs)]
    for ws in weight_sets:
        fold_f1, ys, ps = [], [], []
        for k, rows in enumerate(folds):
            out = {}
            for split in ("val", "test"):
                rs = [r for r in rows if r["split"] == split]
                p = [stage1_probs(res / f"{r}_cv{args.k}f{k}_s{args.seed}", rs, split, prep, device) for r in args.runs]
                out[split] = (np.array([r["label"] for r in rs]), sum(wi * pi for wi, pi in zip(ws, p)), link_tracks(rs),
                              np.array([r["sec"] for r in rs]))
            yv, pv, tv, sv = out["val"]
            best = max([0, 1, 2, None],
                       key=lambda r: M.compute(yv, smooth(pv, tv, sv, r).argmax(1), CLASSES)["macro_f1"])
            yt, pt, tt, st = out["test"]
            pred = smooth(pt, tt, st, best).argmax(1)
            fold_f1.append(M.compute(yt, pred, CLASSES)["macro_f1"])
            ys.append(yt)
            ps.append(pred)
        agg = M.compute(np.concatenate(ys), np.concatenate(ps), CLASSES)
        print(f"pesos {[round(x, 2) for x in ws]}: folds {np.round(fold_f1, 3)} média {np.mean(fold_f1):.3f} ± "
              f"{np.std(fold_f1, ddof=1):.3f} | agregado {agg['macro_f1']:.3f} acc {agg['accuracy']:.3f}")


if __name__ == "__main__":
    main()
