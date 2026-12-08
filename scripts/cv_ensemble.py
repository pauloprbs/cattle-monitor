import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from cattle_monitor.behavior import metrics as M
from cattle_monitor.behavior.cbvd5 import CLASSES, apply_cv_split, read_samples_csv
from cattle_monitor.behavior.predictions import stage1_probs
from cattle_monitor.behavior.tracks import link_tracks, smooth

prep, res = Path("data/cbvd-5-prep"), Path("results")
base = read_samples_csv(prep / "samples.csv")
runs = ["B_finetune_efficientnet_v2_s_center", "B_finetune_center"]
cpu = torch.device("cpu")
for w in (1.0, 0.7, 0.5):
    fold_f1, ys, ps = [], [], []
    for k in range(5):
        rows = apply_cv_split(base, 10, 5, k, 0.15, 42)
        out = {}
        for split in ("val", "test"):
            rs = [r for r in rows if r["split"] == split]
            p = [stage1_probs(res / f"{r}_cv5f{k}_s1", rs, split, prep, cpu) for r in runs]
            out[split] = (np.array([r["label"] for r in rs]), w * p[0] + (1 - w) * p[1], link_tracks(rs),
                          np.array([r["sec"] for r in rs]))
        yv, pv, tv, sv = out["val"]
        best = max([0, 1, 2, None], key=lambda r: M.compute(yv, smooth(pv, tv, sv, r).argmax(1), CLASSES)["macro_f1"])
        yt, pt, tt, st = out["test"]
        pred = smooth(pt, tt, st, best).argmax(1)
        fold_f1.append(M.compute(yt, pred, CLASSES)["macro_f1"])
        ys.append(yt); ps.append(pred)
    agg = M.compute(np.concatenate(ys), np.concatenate(ps), CLASSES)
    print(f"peso EffNet {w}: folds {np.round(fold_f1, 3)} média {np.mean(fold_f1):.3f} ± {np.std(fold_f1, ddof=1):.3f} "
          f"| agregado {agg['macro_f1']:.3f} acc {agg['accuracy']:.3f}")
