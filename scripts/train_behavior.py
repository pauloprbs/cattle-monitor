"""Treina e avalia os baselines de comportamento no CBVD-5.

    # A: ResNet18 congelada (features de extract_features.py) + LSTM
    python scripts/train_behavior.py --mode frozen
    # B: mesmo modelo, layer4 da ResNet18 descongelada (lê as tiras JPEG)
    python scripts/train_behavior.py --mode finetune [--batch-size 4]
    # Ablação temporal: só o quadro central (A ou B); média dos frames (só A)
    python scripts/train_behavior.py --mode finetune --temporal center

Seleção do melhor checkpoint por macro-F1 no val; métricas finais no test.
Saídas em results/<run>/: metrics.json, confusion_matrix.csv, history.csv, config.yaml, best.pt
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import yaml
from torch import nn
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.cbvd5 import CLASSES, apply_cv_split, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.data import FeatureDataset, StripDataset  # noqa: E402
from cattle_monitor.behavior.model import BACKBONES, FEATURE_DIM, CNNLSTM, LSTMHead  # noqa: E402
from cattle_monitor.behavior.training import class_weights, plain, run_epoch, seed_all  # noqa: E402
from cattle_monitor.log import setup_logging  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--mode", choices=["frozen", "finetune"], required=True)
    ap.add_argument("--batch-size", type=int)
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--num-workers", type=int)
    ap.add_argument("--augment", action="store_true", help="liga augmentação (só finetune)")
    ap.add_argument("--augment-strong", action="store_true",
                    help="E13: recorte, cinza, gama, ruído e desfoque (só finetune)")
    ap.add_argument("--temporal", choices=["lstm", "center", "mean"], default="lstm",
                    help="lstm = 16 frames em ordem; center = só o frame central "
                         "(quadro-chave); mean = média dos 16 frames, sem ordem (só frozen)")
    ap.add_argument("--lr-backbone", type=float, help="só finetune: sobrescreve finetune.lr_backbone")
    ap.add_argument("--backbone", choices=list(BACKBONES), default="resnet18", help="só finetune")
    ap.add_argument("--trainable", nargs="+", help="só finetune: blocos a descongelar "
                    "(padrão: layer4 na ResNet18, último estágio nos outros)")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--cv-fold", type=int, help="só finetune: validação cruzada por blocos de vídeo, "
                    "fold 0..k-1 vira o test (ignora a coluna split do samples.csv)")
    ap.add_argument("--cv-k", type=int, default=5)
    ap.add_argument("--run-name")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()

    cfg = load_config(args.config)
    mcfg, tcfg = cfg[args.mode], cfg["train"]
    if args.batch_size:
        mcfg["batch_size"] = args.batch_size
    if args.epochs:
        mcfg["epochs"] = args.epochs
    if args.num_workers is not None:
        tcfg["num_workers"] = args.num_workers
    if args.augment:
        mcfg["augment"] = True
    if args.augment_strong:
        mcfg["augment"] = "strong"
    if args.seed is not None:
        tcfg["seed"] = args.seed
    if args.lr_backbone is not None:
        if args.mode != "finetune":
            ap.error("--lr-backbone só existe no modo finetune")
        mcfg["lr_backbone"] = args.lr_backbone
    if args.mode == "frozen" and (args.backbone != "resnet18" or args.trainable):
        ap.error("--backbone/--trainable só existem no modo finetune")
    if args.mode == "finetune":
        if args.trainable:
            mcfg["trainable_layers"] = args.trainable
        elif args.backbone != "resnet18":
            mcfg["trainable_layers"] = BACKBONES[args.backbone][1]
    if args.cv_fold is not None and args.mode != "finetune":
        ap.error("--cv-fold só existe no modo finetune")
    if args.temporal == "mean" and args.mode != "frozen":
        ap.error("--temporal mean só existe no modo frozen")
    run = args.run_name or {"frozen": "A_frozen", "finetune": "B_finetune"}[args.mode] + (
        f"_{args.backbone}" if args.backbone != "resnet18" else "") + (
        ("_augs" if mcfg.get("augment") == "strong" else "_aug") if mcfg.get("augment") else "") + (
        f"_{args.temporal}" if args.temporal != "lstm" else "") + (
        f"_lrb{args.lr_backbone:g}" if args.lr_backbone is not None else "") + (
        f"_cv{args.cv_k}f{args.cv_fold}" if args.cv_fold is not None else "") + (
        f"_s{args.seed}" if args.seed is not None else "")
    out_dir = cfg["results_dir"] / run
    out_dir.mkdir(parents=True, exist_ok=True)
    log = setup_logging("INFO", json_file=out_dir / "train.jsonl").getChild("train")
    seed_all(tcfg["seed"])

    prep, window, crop = cfg["data"]["prep_dir"], cfg["clip"]["window"], cfg["clip"]["crop"]
    device = torch.device(args.device)
    use_bf16 = device.type == "cuda" and torch.cuda.is_bf16_supported()
    nw = tcfg["num_workers"]
    mc = cfg["model"]

    if args.mode == "frozen":
        z = np.load(prep / f"features_resnet18_w{window}_c{crop}.npz")
        split, feats = z["split"], z["feats"]
        if args.temporal == "center":  # sequência de 1 passo: o quadro-chave anotado
            feats = feats[:, window // 2:window // 2 + 1]
        elif args.temporal == "mean":
            feats = feats.astype(np.float32).mean(axis=1, keepdims=True)
        sets = {s: FeatureDataset(feats[split == s], z["labels"][split == s]) for s in ("train", "val", "test")}
        train_labels = z["labels"][split == "train"]
        model = LSTMHead(FEATURE_DIM, mc["lstm_hidden"], mc["lstm_layers"], len(CLASSES), mc["dropout"])
        params = [{"params": model.parameters(), "lr": mcfg["lr"]}]
        nw = 0  # tudo em memória
    else:
        rows = read_samples_csv(prep / "samples.csv")
        if args.cv_fold is not None:
            sc = cfg["split"]
            rows = apply_cv_split(rows, sc["block_size"], args.cv_k, args.cv_fold, sc["fractions"][1], sc["seed"])
        clips_dir = prep / f"clips_w{window}_c{crop}"
        sets = {s: StripDataset([r for r in rows if r["split"] == s], clips_dir, window,
                                train_aug=(s == "train" and mcfg.get("augment", False)),
                                center_only=(args.temporal == "center"))
                for s in ("train", "val", "test")}
        train_labels = [r["label"] for r in rows if r["split"] == "train"]
        model = CNNLSTM(len(CLASSES), mc["lstm_hidden"], mc["lstm_layers"], mc["dropout"],
                        trainable_layers=mcfg["trainable_layers"], backbone=args.backbone)
        params = [
            {"params": model.head.parameters(), "lr": mcfg["lr_head"]},
            {"params": [p for p in model.backbone.parameters() if p.requires_grad], "lr": mcfg["lr_backbone"]},
        ]

    model.to(device)
    bs = mcfg["batch_size"]
    dls = {s: DataLoader(ds, batch_size=bs, shuffle=(s == "train"), num_workers=nw,
                         pin_memory=device.type == "cuda", persistent_workers=nw > 0)
           for s, ds in sets.items()}
    weights = class_weights(train_labels, len(CLASSES), tcfg["class_weighting"])
    loss_fn = nn.CrossEntropyLoss(weight=weights.to(device) if weights is not None else None)
    opt = torch.optim.AdamW(params, weight_decay=tcfg["weight_decay"])

    n_trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    log.info("início", extra={"run": run, "mode": args.mode, "device": str(device), "bf16": use_bf16,
                              "batch_size": bs, "trainable_params": n_trainable,
                              "n": {s: len(d) for s, d in sets.items()},
                              "train_dist": dict(Counter(CLASSES[i] for i in train_labels))})
    (out_dir / "config.yaml").write_text(
        yaml.safe_dump(plain({**cfg, "run": run, "mode": args.mode, "temporal": args.temporal,
                              "backbone": args.backbone,
                              "cv": None if args.cv_fold is None else {"k": args.cv_k, "fold": args.cv_fold}}),
                       allow_unicode=True), encoding="utf-8")

    best_f1, best_epoch, history = -1.0, -1, []
    t0 = time.time()
    for epoch in range(1, mcfg["epochs"] + 1):
        tr_loss, yt, yp = run_epoch(model, dls["train"], device, use_bf16, loss_fn, opt)
        va_loss, vt, vp = run_epoch(model, dls["val"], device, use_bf16, loss_fn)
        tr_m, va_m = M.compute(yt, yp, CLASSES), M.compute(vt, vp, CLASSES)
        row = {"epoch": epoch, "train_loss": tr_loss, "train_macro_f1": tr_m["macro_f1"],
               "val_loss": va_loss, "val_acc": va_m["accuracy"], "val_macro_f1": va_m["macro_f1"],
               "elapsed_s": round(time.time() - t0, 1)}
        history.append(row)
        log.info("época", extra=row)
        if va_m["macro_f1"] > best_f1:
            best_f1, best_epoch = va_m["macro_f1"], epoch
            torch.save(model.state_dict(), out_dir / "best.pt")
        elif epoch - best_epoch >= tcfg["patience"]:
            log.info("early stopping", extra={"epoch": epoch, "best_epoch": best_epoch})
            break

    with (out_dir / "history.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(history[0]))
        w.writeheader()
        w.writerows(history)

    model.load_state_dict(torch.load(out_dir / "best.pt", map_location=device))
    _, tt, tp = run_epoch(model, dls["test"], device, use_bf16, loss_fn)
    test_m = M.compute(tt, tp, CLASSES)
    _, vt, vp = run_epoch(model, dls["val"], device, use_bf16, loss_fn)
    test_m.update({"run": run, "best_epoch": best_epoch, "val_macro_f1": M.compute(vt, vp, CLASSES)["macro_f1"],
                   "train_time_s": round(time.time() - t0, 1), "trainable_params": n_trainable})
    M.save(test_m, out_dir)
    log.info("teste", extra={"accuracy": test_m["accuracy"], "macro_f1": test_m["macro_f1"]})
    print(f"\n[{run}] test (melhor época {best_epoch})\n" + M.markdown_table(test_m))


if __name__ == "__main__":
    main()
