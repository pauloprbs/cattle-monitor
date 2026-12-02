"""Baseline A, passo 1: features da ResNet18 congelada (ImageNet) para cada frame dos clipes.

    python scripts/extract_features.py --config configs/cbvd5.yaml [--batch-size 32]

Saída: data.prep_dir/features_resnet18_w{window}_c{crop}.npz com feats (N, T, 512) float16,
labels, sample_ids e split (na ordem de samples.csv).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior.cbvd5 import read_samples_csv  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.data import StripDataset  # noqa: E402
from cattle_monitor.behavior.model import build_backbone  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--batch-size", type=int, default=32, help="clipes por lote")
    ap.add_argument("--num-workers", type=int, default=None)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    prep, window, crop = cfg["data"]["prep_dir"], cfg["clip"]["window"], cfg["clip"]["crop"]

    rows = read_samples_csv(prep / "samples.csv")
    ds = StripDataset(rows, prep / f"clips_w{window}_c{crop}", window)
    dl = DataLoader(ds, batch_size=args.batch_size, shuffle=False,
                    num_workers=args.num_workers or cfg["train"]["num_workers"], pin_memory=True)

    device = torch.device(args.device)
    net = build_backbone(pretrained=True).to(device).eval()
    use_bf16 = device.type == "cuda" and torch.cuda.is_bf16_supported()
    feats = np.zeros((len(ds), window, 512), dtype=np.float16)
    i, t0 = 0, time.time()
    with torch.inference_mode(), torch.autocast(device.type, dtype=torch.bfloat16, enabled=use_bf16):
        for clips, _ in dl:
            b = clips.shape[0]
            f = net(clips.to(device, non_blocking=True).flatten(0, 1)).float().view(b, window, -1)
            feats[i:i + b] = f.cpu().numpy().astype(np.float16)
            i += b
            if (i // b) % 50 == 0:
                print(f"{i}/{len(ds)} clipes ({time.time() - t0:.0f}s)", flush=True)

    out = prep / f"features_resnet18_w{window}_c{crop}.npz"
    np.savez(out, feats=feats, labels=np.array([r["label"] for r in rows]),
             sample_ids=np.array([r["sample_id"] for r in rows]),
             split=np.array([r["split"] for r in rows]))
    print(f"salvo {out} {feats.shape} em {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
