"""E11: correção do desvio de prior (EM sem rótulos) na etapa 1, com e sem média na trilha.

    python scripts/eval_prior_shift.py [--stage1 B_finetune_center] [--seeds 1 2 3]

Motivação: a fração de ruminação entre vacas deitadas é 0,49-0,60 no train, 0,38-0,51 no
val e 0,76-0,86 no test. O EM (behavior/prior_shift.py) estima o prior de cada conjunto
só com as probabilidades preditas, sem rótulos. Temperatura (calibração) ajustada no val
por máxima verossimilhança, como pede o EM. Saída: results/prior_shift_<stage1>.md
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import CLASSES, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.predictions import stage1_probs  # noqa: E402
from cattle_monitor.behavior.prior_shift import effective_train_prior, em_prior  # noqa: E402
from cattle_monitor.behavior.tracks import link_tracks, smooth  # noqa: E402


def fit_temperature(probs: np.ndarray, y: np.ndarray) -> float:
    logp = np.log(np.clip(probs, 1e-12, 1))
    best = (1.0, np.inf)
    for t in np.arange(0.5, 5.01, 0.05):
        z = logp / t
        z = z - z.max(1, keepdims=True)
        nll = -(z[np.arange(len(y)), y] - np.log(np.exp(z).sum(1))).mean()
        if nll < best[1]:
            best = (float(t), nll)
    return best[0]


def temper(probs: np.ndarray, t: float) -> np.ndarray:
    z = np.log(np.clip(probs, 1e-12, 1)) / t
    z = np.exp(z - z.max(1, keepdims=True))
    return z / z.sum(1, keepdims=True)


def f(x: float) -> str:
    return f"{x:.3f}".replace(".", ",")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--stage1", default="B_finetune_center")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    res, prep, device = cfg["results_dir"], cfg["data"]["prep_dir"], torch.device(args.device)
    allr = read_samples_csv(prep / "samples.csv")
    counts = Counter(r["label"] for r in allr if r["split"] == "train")
    pi_train = effective_train_prior([counts[i] for i in range(len(CLASSES))], cfg["train"]["class_weighting"])
    rows = {s: [r for r in allr if r["split"] == s] for s in ("val", "test")}
    meta = {s: (np.array([r["label"] for r in rs]), link_tracks(rs), np.array([r["sec"] for r in rs]))
            for s, rs in rows.items()}

    variants = ["sem ajuste (E07)", "média na trilha (E09)", "EM", "EM + temperatura",
                "temperatura + EM + trilha"]
    scores = {v: {"val": [], "test": []} for v in variants}
    per_class = {v: [] for v in variants}
    priors, temps = [], []
    for seed in args.seeds:
        run = res / f"{args.stage1}_s{seed}"
        p = {s: stage1_probs(run, rs, s, prep, device) for s, rs in rows.items()}
        t = fit_temperature(p["val"], meta["val"][0])
        temps.append(t)
        for s in ("val", "test"):
            y, tr, sec = meta[s]
            pt = temper(p[s], t)
            em_t, prior = em_prior(pt, pi_train)
            out = {
                "sem ajuste (E07)": p[s],
                "média na trilha (E09)": smooth(p[s], tr, sec, None),
                "EM": em_prior(p[s], pi_train)[0],
                "EM + temperatura": em_t,
                "temperatura + EM + trilha": smooth(em_t, tr, sec, None),
            }
            if s == "test":
                priors.append(prior)
            for v, pr in out.items():
                m = M.compute(y, pr.argmax(1), CLASSES)
                scores[v][s].append(m["macro_f1"])
                if s == "test":
                    per_class[v].append([m["per_class"][c]["f1"] for c in CLASSES])

    y_test = meta["test"][0]
    true_prior = np.bincount(y_test, minlength=len(CLASSES)) / len(y_test)
    lines = [f"# E11: correção do desvio de prior ({args.stage1}, sementes {args.seeds})", "",
             f"Temperatura ajustada no val: {', '.join(f(t) for t in temps)}.", "",
             "| prior | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES),
             "| treino efetivo (peso 1/√n) | " + " | ".join(f(x) for x in pi_train) + " |",
             "| test, estimado pelo EM (média) | " + " | ".join(f(x) for x in np.mean(priors, 0)) + " |",
             "| test, real | " + " | ".join(f(x) for x in true_prior) + " |", "",
             "| variante | macro-F1 val | macro-F1 test | " + " | ".join(f"F1 {c}" for c in CLASSES) + " |",
             "|---|---|---|" + "---|" * len(CLASSES)]
    for v in variants:
        sd = f" ± {f(np.std(scores[v]['test'], ddof=1))}" if len(args.seeds) > 1 else ""
        lines.append(f"| {v} | {f(np.mean(scores[v]['val']))} | {f(np.mean(scores[v]['test']))}{sd} | "
                     + " | ".join(f(x) for x in np.mean(per_class[v], 0)) + " |")
    lines += ["", "Por semente (test): " + "; ".join(
        f"{v}: " + ", ".join(f(x) for x in scores[v]["test"]) for v in variants) + "."]
    out = res / f"prior_shift_{args.stage1}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
