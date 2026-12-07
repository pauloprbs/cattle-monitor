"""Intervalos de confiança (95%) por bootstrap sobre os vídeos do test.

    python scripts/bootstrap_ci.py [--n 2000]

Usa as predições guardadas em results/<run>/predictions_test.csv (rodar antes
eval_two_stage.py / eval_tracks.py). Compara, em pares (mesmas reamostragens):
  - E09 x E07: etapa 1 com média na trilha x sem (sementes 1-3)
  - E08 x E07: duas etapas x etapa 1 (sementes com C_chew)
Uma diferença é "significativa" se o IC 95% da diferença não contém zero.
Saída: results/bootstrap_ci.md
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior.cbvd5 import CLASSES, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.predictions import stage1_probs, stage2_probs  # noqa: E402
from cattle_monitor.behavior.stats import bootstrap_by_group, ci  # noqa: E402
from cattle_monitor.behavior.tracks import link_tracks, smooth  # noqa: E402
from cattle_monitor.behavior.two_stage import combine  # noqa: E402

LABELS = list(range(len(CLASSES)))


def mf1(y, p, idx) -> float:
    return f1_score(y[idx], p[idx], labels=LABELS, average="macro", zero_division=0)


def f(x: float) -> str:
    return f"{x:+.3f}".replace(".", ",") if x < 0 else f"{x:.3f}".replace(".", ",")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--stage1", default="B_finetune_center")
    ap.add_argument("--stage2", default="C_chew")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--vs", nargs="+", default=[], metavar="RUN",
                    help="outras etapas 1 a comparar com --stage1, com e sem média na trilha")
    args = ap.parse_args()
    cfg = load_config(args.config)
    res, prep = cfg["results_dir"], cfg["data"]["prep_dir"]
    rows = [r for r in read_samples_csv(prep / "samples.csv") if r["split"] == "test"]
    y = np.array([r["label"] for r in rows])
    vid = np.array([r["video_id"] for r in rows])
    track = link_tracks(rows)
    secs = np.array([r["sec"] for r in rows])
    cpu = torch.device("cpu")

    comps = []  # (nome, semente, pred_a, pred_b)
    for s in args.seeds:
        p1 = stage1_probs(res / f"{args.stage1}_s{s}", rows, "test", prep, cpu)
        raw, smo = p1.argmax(1), smooth(p1, track, secs, None).argmax(1)
        comps.append(("E09 média na trilha − E07 sem média", s, smo, raw))
        if (res / f"{args.stage2}_s{s}" / "predictions_test.csv").is_file():
            p2 = stage2_probs(res / f"{args.stage2}_s{s}", rows, "test", prep, cpu)
            comps.append(("E08 duas etapas − E07 etapa 1", s, combine(raw, p2, 0.5), raw))
        for other in args.vs:
            q = stage1_probs(res / f"{other}_s{s}", rows, "test", prep, cpu)
            comps.append((f"{other} − {args.stage1}", s, q.argmax(1), raw))
            comps.append((f"{other} + trilha − {args.stage1} + trilha", s,
                          smooth(q, track, secs, None).argmax(1), smo))

    lines = [f"# IC 95% por bootstrap sobre os vídeos do test ({len(np.unique(vid))} vídeos, "
             f"{args.n} reamostragens)", "",
             "| comparação | semente | macro-F1 A | IC 95% A | diferença A − B | IC 95% da diferença | P(dif > 0) |",
             "|---|---|---|---|---|---|---|"]
    for name, s, pa, pb in comps:
        ra = bootstrap_by_group(vid, lambda idx: mf1(y, pa, idx), args.n, seed=s)
        rd = bootstrap_by_group(vid, lambda idx: mf1(y, pa, idx) - mf1(y, pb, idx), args.n, seed=s)
        lo, hi = ci(ra)
        dlo, dhi = ci(rd)
        lines.append(f"| {name} | {s} | {f(mf1(y, pa, np.arange(len(y))))} | {f(lo)} a {f(hi)} | "
                     f"{f(mf1(y, pa, np.arange(len(y))) - mf1(y, pb, np.arange(len(y))))} | "
                     f"{f(dlo)} a {f(dhi)} | {(rd > 0).mean():.2f} |".replace("0.", "0,"))
    out = res / ("bootstrap_ci.md" if not args.vs else "bootstrap_ci_backbones.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
