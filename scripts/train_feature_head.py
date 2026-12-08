"""E15: cabeça MLP sobre features congeladas (CLIP / DINOv2), divisão fixa ou validação cruzada.

    python scripts/train_feature_head.py --backbone clip_b16 [--cv-k 5] [--seeds 1] [--fixed-split]

Para cada fold (ou só a divisão fixa do samples.csv com --fixed-split), treina
LayerNorm -> Linear(D, hidden) -> GELU -> Dropout -> Linear(hidden, 5) com AdamW, peso de classe
1/√n (como os outros baselines) e early stopping por macro-F1 no val. Grava, no mesmo formato
dos outros runs (lido por eval_cv.py, cv_ensemble.py e eval_tracks.py):
results/F_<backbone>[_cv<k>f<f>]_s<seed>/{predictions_val.csv, predictions_test.csv, metrics.json,
confusion_matrix.csv, config.yaml}
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import yaml
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import CLASSES, apply_cv_split, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.foundation import FOUNDATION  # noqa: E402
from cattle_monitor.behavior.training import class_weights, plain, seed_all  # noqa: E402


def head(dim: int, hidden: int, dropout: float) -> nn.Module:
    return nn.Sequential(nn.LayerNorm(dim), nn.Linear(dim, hidden), nn.GELU(), nn.Dropout(dropout),
                         nn.Linear(hidden, len(CLASSES)))


def fit(X, y, split, args, weighting, device):
    """Treina e devolve (probabilidades val, probabilidades test, melhor época, macro-F1 val)."""
    Xt = {s: torch.from_numpy(X[split == s]).float().to(device) for s in ("train", "val", "test")}
    yt = torch.from_numpy(y[split == "train"]).long().to(device)
    yv = y[split == "val"]
    model = head(X.shape[1], args.hidden, args.dropout).to(device)
    w = class_weights(list(y[split == "train"]), len(CLASSES), weighting)
    loss_fn = nn.CrossEntropyLoss(weight=w.to(device) if w is not None else None)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    best = (-1.0, 0, None)
    n = len(yt)
    for epoch in range(1, args.epochs + 1):
        model.train()
        for idx in torch.randperm(n, device=device).split(args.batch_size):
            x = Xt["train"][idx]
            x = x + args.feat_noise * torch.randn_like(x)  # regularização leve no espaço de features
            loss = loss_fn(model(x), yt[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            pv = torch.softmax(model(Xt["val"]), 1).cpu().numpy()
        f1 = M.compute(yv, pv.argmax(1), CLASSES)["macro_f1"]
        if f1 > best[0]:
            best = (f1, epoch, {k: v.clone() for k, v in model.state_dict().items()})
        elif epoch - best[1] >= args.patience:
            break
    model.load_state_dict(best[2])
    model.eval()
    with torch.no_grad():
        pv = torch.softmax(model(Xt["val"]), 1).cpu().numpy()
        pt = torch.softmax(model(Xt["test"]), 1).cpu().numpy()
    return pv, pt, best[1], best[0]


def write_preds(path: Path, rows, probs) -> None:
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "class", "pred"] + [f"p_{c}" for c in CLASSES])
        for r, p in zip(rows, probs):
            w.writerow([r["sample_id"], r["class"], int(p.argmax())] + [f"{x:.5f}" for x in p])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--backbone", choices=list(FOUNDATION), required=True)
    ap.add_argument("--cv-k", type=int, default=5)
    ap.add_argument("--fixed-split", action="store_true", help="usa a coluna split do samples.csv (E01–E13)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--hidden", type=int, default=512)
    ap.add_argument("--dropout", type=float, default=0.5)
    ap.add_argument("--feat-noise", type=float, default=0.0)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--weight-decay", type=float, default=1e-2)
    ap.add_argument("--batch-size", type=int, default=256)
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--tag", default="", help="sufixo no nome do run (ex.: variação de hiperparâmetro)")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    prep, res, sc = cfg["data"]["prep_dir"], cfg["results_dir"], cfg["split"]
    z = np.load(prep / f"features_{args.backbone}_c{cfg['clip']['crop']}.npz")
    base = read_samples_csv(prep / "samples.csv")
    assert (z["sample_id"] == np.array([r["sample_id"] for r in base])).all(), "features fora de ordem"
    X, y = z["feats"].astype(np.float32), z["labels"]
    device = torch.device(args.device)

    folds = [(None, base)] if args.fixed_split else [
        (k, apply_cv_split(base, sc["block_size"], args.cv_k, k, sc["fractions"][1], sc["seed"])) for k in range(args.cv_k)]
    for seed in args.seeds:
        scores = []
        for k, rows in folds:
            seed_all(seed)
            split = np.array([r["split"] for r in rows])
            pv, pt, best_epoch, f1v = fit(X, y, split, args, cfg["train"]["class_weighting"], device)
            run = f"F_{args.backbone}{args.tag}" + (f"_cv{args.cv_k}f{k}" if k is not None else "") + f"_s{seed}"
            out = res / run
            out.mkdir(parents=True, exist_ok=True)
            write_preds(out / "predictions_val.csv", [r for r in rows if r["split"] == "val"], pv)
            write_preds(out / "predictions_test.csv", [r for r in rows if r["split"] == "test"], pt)
            m = M.compute(y[split == "test"], pt.argmax(1), CLASSES)
            m.update({"run": run, "best_epoch": best_epoch, "val_macro_f1": f1v})
            M.save(m, out)
            (out / "config.yaml").write_text(yaml.safe_dump(plain({
                **cfg, "run": run, "stage": "feature_head", "backbone": args.backbone,
                "cv": None if k is None else {"k": args.cv_k, "fold": k},
                "head": {kk: getattr(args, kk) for kk in ("hidden", "dropout", "feat_noise", "lr", "weight_decay",
                                                           "batch_size", "epochs", "patience")},
                "train_dist": dict(Counter(CLASSES[i] for i in y[split == "train"]))}), allow_unicode=True),
                encoding="utf-8")
            scores.append(m["macro_f1"])
            print(f"{run}: test macro-F1 {m['macro_f1']:.3f} acc {m['accuracy']:.3f} | val {f1v:.3f} (época {best_epoch})")
        if len(scores) > 1:
            print(f"semente {seed}: média {np.mean(scores):.3f} ± {np.std(scores, ddof=1):.3f}")


if __name__ == "__main__":
    main()
