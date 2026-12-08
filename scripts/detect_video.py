"""Roda o detector em todos os frames do vídeo do 8-Calves e guarda as caixas em cache.

    python scripts/detect_video.py --weights results/detector/yolo11n/weights/best.pt

Saída: <prep_dir>/dets_<nome>.npz com frame (1..N), xyxy (pixels) e conf. Os trackers
(scripts/eval_tracking.py) leem esse arquivo, então a inferência roda uma vez só.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.tracking.calves import load_config  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default="configs/8calves.yaml")
    ap.add_argument("--weights", type=Path, required=True)
    ap.add_argument("--name", default=None, help="padrão: nome da pasta do run do detector")
    ap.add_argument("--conf", type=float, default=None)
    ap.add_argument("--max-det", type=int, default=None)
    ap.add_argument("--imgsz", type=int, default=None)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default="0")
    args = ap.parse_args(argv)

    from ultralytics import YOLO

    cfg = load_config(args.config)
    det, d = cfg["detector"], cfg["data"]
    name = args.name or args.weights.parents[1].name
    out = d["prep_dir"] / f"dets_{name}.npz"
    model = YOLO(str(args.weights))
    frames, boxes, confs = [], [], []
    t0 = time.time()
    stream = model.predict(source=str(d["root"] / d["video"]), stream=True, verbose=False,
                           conf=args.conf or det["det_conf"], max_det=args.max_det or det["max_det"],
                           imgsz=args.imgsz or det["imgsz"], device=args.device, batch=args.batch)
    for i, r in enumerate(stream, start=1):  # frame_id do PKL começa em 1
        b = r.boxes
        n = len(b)
        frames.append(np.full(n, i, np.int32))
        boxes.append(b.xyxy.cpu().numpy().astype(np.float32))
        confs.append(b.conf.cpu().numpy().astype(np.float32))
        if i % 5000 == 0:
            print(f"{i} frames, {i / (time.time() - t0):.0f} fps", flush=True)
    np.savez_compressed(out, frame=np.concatenate(frames), xyxy=np.concatenate(boxes),
                        conf=np.concatenate(confs), n_frames=np.int32(i))
    print(f"{i} frames em {time.time() - t0:.0f} s -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
