"""E15: extrai features congeladas (CLIP / DINOv2) do quadro anotado de todas as amostras.

    python scripts/extract_fm_features.py --backbone {clip_b16,dinov2_b} [--batch-size 64] [--num-workers 4]

Lê o quadro central das tiras clips_w<window>_c<crop> (o mesmo frame do B frame único).
Saída: <prep_dir>/features_<backbone>_c<crop>.npz com sample_id (N,), labels (N,), feats (N, D) float16.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior.cbvd5 import read_samples_csv  # noqa: E402
from cattle_monitor.behavior.clips import load_strip  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402
from cattle_monitor.behavior.foundation import FOUNDATION, embed, load_foundation  # noqa: E402


class CenterFrames(Dataset):
    def __init__(self, rows, clips_dir: Path, window: int):
        self.rows, self.clips_dir, self.window = rows, clips_dir, window

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        frames = load_strip(self.clips_dir / f"{self.rows[i]['sample_id']}.jpg", self.window)
        return torch.from_numpy(np.ascontiguousarray(frames[self.window // 2]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--backbone", choices=list(FOUNDATION), required=True)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--num-workers", type=int, default=4)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()
    cfg = load_config(args.config)
    prep, window, crop = cfg["data"]["prep_dir"], cfg["clip"]["window"], cfg["clip"]["crop"]
    rows = read_samples_csv(prep / "samples.csv")
    device = torch.device(args.device)
    model, to_pixels = load_foundation(args.backbone)
    model.to(device)
    use_bf16 = device.type == "cuda" and torch.cuda.is_bf16_supported()

    dl = DataLoader(CenterFrames(rows, prep / f"clips_w{window}_c{crop}", window),
                    batch_size=args.batch_size, num_workers=args.num_workers)
    feats, t0 = [], time.time()
    for i, imgs in enumerate(dl):
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=use_bf16):
            f = embed(args.backbone, model, to_pixels(imgs).to(device, non_blocking=True))
        feats.append(f.float().cpu())
        if i % 50 == 0:
            print(f"{(i + 1) * args.batch_size}/{len(rows)} ({time.time() - t0:.0f} s)", flush=True)
    feats = torch.cat(feats).numpy().astype(np.float16)
    out = prep / f"features_{args.backbone}_c{crop}.npz"
    np.savez(out, sample_id=np.array([r["sample_id"] for r in rows]),
             labels=np.array([r["label"] for r in rows]), feats=feats)
    print(f"{feats.shape} -> {out} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
