"""E08, etapa 2: especialista "mastigando ou não" (ruminacao x deitado) com modelo de vídeo 3D.

    python scripts/prepare_cbvd5.py --window 32 --stride 2 --crop 112   # uma vez: clipes longos
    python scripts/train_chew.py [--seed 1] [--batch-size 8] [--num-workers 4]

Treina e escolhe o checkpoint (macro-F1 no val) só com amostras ruminacao e deitado.
No fim, roda o modelo em TODAS as amostras do test (a etapa 1 pode encaminhar qualquer
uma) e salva predictions_test.csv, usado por scripts/eval_two_stage.py.
Saídas em results/<run>/: metrics.json (test, só ruminacao+deitado), confusion_matrix.csv,
history.csv, config.yaml, train.jsonl, predictions_test.csv, best.pt
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import Counter
from pathlib import Path

import torch
import yaml
from torch import nn
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.data import VideoClipDataset  # noqa: E402
from cattle_monitor.behavior.model import build_video_classifier  # noqa: E402
from cattle_monitor.behavior.training import (class_weights, plain, predict_proba,  # noqa: E402
                                              run_epoch, seed_all)
from cattle_monitor.log import setup_logging  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--batch-size", type=int)
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--num-workers", type=int)
    ap.add_argument("--no-augment", action="store_true")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--run-name")
    ap.add_argument("--limit", type=int, help="depuração: no máximo N amostras por split")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ccfg, tcfg = cfg["chew"], cfg["train"]
    for key, val in (("batch_size", args.batch_size), ("epochs", args.epochs)):
        if val:
            ccfg[key] = val
    if args.num_workers is not None:
        tcfg["num_workers"] = args.num_workers
    if args.no_augment:
        ccfg["augment"] = False
    if args.seed is not None:
        tcfg["seed"] = args.seed
    run = args.run_name or "C_chew" + ("_noaug" if not ccfg["augment"] else "") + (
        f"_s{args.seed}" if args.seed is not None else "")
    out_dir = cfg["results_dir"] / run
    out_dir.mkdir(parents=True, exist_ok=True)
    log = setup_logging("INFO", json_file=out_dir / "train.jsonl").getChild("chew")
    seed_all(tcfg["seed"])

    classes = ccfg["classes"]
    prep, window = cfg["data"]["prep_dir"], ccfg["window"]
    clips_dir = prep / f"clips_w{window}_s{ccfg['stride']}_c{ccfg['crop']}"
    rows = read_samples_csv(prep / "samples.csv")
    chew_rows = {s: [r for r in rows if r["split"] == s and r["class"] in classes] for s in ("train", "val", "test")}
    test_all = [r for r in rows if r["split"] == "test"]
    if args.limit:
        chew_rows = {s: rs[:args.limit] for s, rs in chew_rows.items()}
        test_all = test_all[:args.limit]
    sets = {s: VideoClipDataset(rs, [classes.index(r["class"]) for r in rs], clips_dir, window,
                                train_aug=(s == "train" and ccfg["augment"]))
            for s, rs in chew_rows.items()}
    sets["test_all"] = VideoClipDataset(test_all, [-1] * len(test_all), clips_dir, window)

    device = torch.device(args.device)
    # Sem isto as convoluções 3D usam um algoritmo lento (época de >1 h em vez de ~10 min).
    torch.backends.cudnn.benchmark = True
    use_bf16 = device.type == "cuda" and torch.cuda.is_bf16_supported()
    nw, bs = tcfg["num_workers"], ccfg["batch_size"]
    dls = {s: DataLoader(ds, batch_size=bs, shuffle=(s == "train"), num_workers=nw,
                         pin_memory=device.type == "cuda", persistent_workers=nw > 0 and s != "test_all")
           for s, ds in sets.items()}

    model = build_video_classifier(len(classes), ccfg["dropout"]).to(device)
    head = list(model.fc.parameters())
    head_ids = {id(p) for p in head}
    opt = torch.optim.AdamW([
        {"params": head, "lr": ccfg["lr_head"]},
        {"params": [p for p in model.parameters() if id(p) not in head_ids], "lr": ccfg["lr_backbone"]},
    ], weight_decay=tcfg["weight_decay"])
    train_labels = sets["train"].labels
    weights = class_weights(train_labels, len(classes), tcfg["class_weighting"])
    loss_fn = nn.CrossEntropyLoss(weight=weights.to(device) if weights is not None else None)

    n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    log.info("início", extra={"run": run, "device": str(device), "bf16": use_bf16, "batch_size": bs,
                              "trainable_params": n_params, "clips_dir": str(clips_dir),
                              "n": {s: len(d) for s, d in sets.items()},
                              "train_dist": dict(Counter(classes[i] for i in train_labels))})
    (out_dir / "config.yaml").write_text(
        yaml.safe_dump(plain({**cfg, "run": run, "stage": "chew"}), allow_unicode=True), encoding="utf-8")

    best_f1, best_epoch, history = -1.0, -1, []
    t0 = time.time()
    for epoch in range(1, ccfg["epochs"] + 1):
        tr_loss, yt, yp = run_epoch(model, dls["train"], device, use_bf16, loss_fn, opt)
        va_loss, vt, vp = run_epoch(model, dls["val"], device, use_bf16, loss_fn)
        tr_m, va_m = M.compute(yt, yp, classes), M.compute(vt, vp, classes)
        row = {"epoch": epoch, "train_loss": tr_loss, "train_macro_f1": tr_m["macro_f1"],
               "val_loss": va_loss, "val_acc": va_m["accuracy"], "val_macro_f1": va_m["macro_f1"],
               "elapsed_s": round(time.time() - t0, 1)}
        history.append(row)
        log.info("época", extra=row)
        if va_m["macro_f1"] > best_f1:
            best_f1, best_epoch = va_m["macro_f1"], epoch
            torch.save(model.state_dict(), out_dir / "best.pt")
        elif epoch - best_epoch >= ccfg["patience"]:
            log.info("early stopping", extra={"epoch": epoch, "best_epoch": best_epoch})
            break

    with (out_dir / "history.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(history[0]))
        w.writeheader()
        w.writerows(history)

    model.load_state_dict(torch.load(out_dir / "best.pt", map_location=device))
    _, tt, tp = run_epoch(model, dls["test"], device, use_bf16, loss_fn)
    _, vt, vp = run_epoch(model, dls["val"], device, use_bf16, loss_fn)
    test_m = M.compute(tt, tp, classes)
    test_m.update({"run": run, "best_epoch": best_epoch, "val_macro_f1": M.compute(vt, vp, classes)["macro_f1"],
                   "train_time_s": round(time.time() - t0, 1), "trainable_params": n_params})
    M.save(test_m, out_dir)

    probs = predict_proba(model, dls["test_all"], device, use_bf16)
    with (out_dir / "predictions_test.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "class", f"p_{classes[1]}"])
        for r, p in zip(test_all, probs):
            w.writerow([r["sample_id"], r["class"], f"{p[1]:.5f}"])

    log.info("teste", extra={"accuracy": test_m["accuracy"], "macro_f1": test_m["macro_f1"]})
    print(f"\n[{run}] test ruminacao x deitado (melhor época {best_epoch})\n" + M.markdown_table(test_m))


if __name__ == "__main__":
    main()
