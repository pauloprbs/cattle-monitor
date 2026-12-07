"""Probabilidades das etapas 1 e 2 num split, calculadas uma vez e guardadas em
results/<run>/predictions_<split>.csv (usadas por eval_two_stage.py e eval_tracks.py)."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import torch
import yaml
from torch.utils.data import DataLoader

from .cbvd5 import CLASSES
from .data import StripDataset, VideoClipDataset
from .model import CNNLSTM, build_video_classifier
from .training import predict_proba


def _read_cache(path: Path, rows: list[dict], cols: list[str]) -> np.ndarray | None:
    if not path.is_file():
        return None
    with path.open(newline="") as fh:
        got = {int(r["sample_id"]): [float(r[c]) for c in cols] for r in csv.DictReader(fh)}
    if not all(r["sample_id"] in got for r in rows):
        return None
    return np.array([got[r["sample_id"]] for r in rows])


def _use_bf16(device: torch.device) -> bool:
    return device.type == "cuda" and torch.cuda.is_bf16_supported()


def stage1_probs(run_dir: Path, rows: list[dict], split: str, prep_dir: Path, device,
                 batch_size: int = 64, num_workers: int = 2) -> np.ndarray:
    """(N, 5) probabilidades da etapa 1 (CNN+LSTM/frame único do train_behavior.py)."""
    cache = run_dir / f"predictions_{split}.csv"
    cols = [f"p_{c}" for c in CLASSES]
    probs = _read_cache(cache, rows, cols)
    if probs is not None:
        return probs
    rcfg = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    mc = rcfg["model"]
    model = CNNLSTM(len(CLASSES), mc["lstm_hidden"], mc["lstm_layers"], mc["dropout"],
                    trainable_layers=rcfg["finetune"]["trainable_layers"], pretrained=False,
                    backbone=rcfg.get("backbone", "resnet18"))
    model.load_state_dict(torch.load(run_dir / "best.pt", map_location=device))
    model.to(device)
    window, crop = rcfg["clip"]["window"], rcfg["clip"]["crop"]
    ds = StripDataset(rows, Path(prep_dir) / f"clips_w{window}_c{crop}", window,
                      center_only=rcfg.get("temporal") == "center")
    probs = predict_proba(model, DataLoader(ds, batch_size=batch_size, num_workers=num_workers),
                          device, _use_bf16(device))
    with cache.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "class", "pred"] + cols)
        for r, pr in zip(rows, probs):
            w.writerow([r["sample_id"], r["class"], int(pr.argmax())] + [f"{x:.5f}" for x in pr])
    return probs


def stage2_probs(run_dir: Path, rows: list[dict], split: str, prep_dir: Path, device,
                 batch_size: int = 8, num_workers: int = 2) -> np.ndarray:
    """(N,) probabilidade de ruminacao da etapa 2 (train_chew.py)."""
    cache = run_dir / f"predictions_{split}.csv"
    probs = _read_cache(cache, rows, ["p_ruminacao"])
    if probs is not None:
        return probs[:, 0]
    rcfg = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8"))
    cc = rcfg["chew"]
    model = build_video_classifier(len(cc["classes"]), cc["dropout"], pretrained=False)
    model.load_state_dict(torch.load(run_dir / "best.pt", map_location=device))
    model.to(device)
    torch.backends.cudnn.benchmark = True
    clips = Path(prep_dir) / f"clips_w{cc['window']}_s{cc['stride']}_c{cc['crop']}"
    ds = VideoClipDataset(rows, [-1] * len(rows), clips, cc["window"])
    p = predict_proba(model, DataLoader(ds, batch_size=batch_size, num_workers=num_workers),
                      device, _use_bf16(device))[:, cc["classes"].index("ruminacao")]
    with cache.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "class", "p_ruminacao"])
        for r, x in zip(rows, p):
            w.writerow([r["sample_id"], r["class"], f"{x:.5f}"])
    return p
