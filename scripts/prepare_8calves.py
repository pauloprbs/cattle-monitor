"""Prepara o 8-Calves para o detector: dataset YOLO (divisão oficial) e frames de teste do vídeo.

    python scripts/prepare_8calves.py
    python scripts/prepare_8calves.py --test-stride 10

Saída em data.prep_dir:
    yolo/{train,val}/{images,labels}, yolo/data.yaml   (500 / 100 frames anotados à mão)
    video_test_s<N>/{images,labels}, data_test_s<N>.yaml  (1 frame a cada N do vídeo, rótulos do PKL)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.tracking.calves import build_yolo_dataset, load_config  # noqa: E402

import pandas as pd  # noqa: E402


def write_test_frames(video: Path, pkl: Path, out_dir: Path, stride: int, width: int, height: int) -> int:
    raw = pd.read_pickle(pkl)
    by_frame = {f: g for f, g in raw.groupby("frame_id")}
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    (out_dir / "labels").mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video))
    frame, written = 0, 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        frame += 1  # frame_id do PKL começa em 1
        if (frame - 1) % stride:
            continue
        assert img.shape[:2] == (height, width), img.shape
        name = f"frame_{frame:05d}"
        cv2.imwrite(str(out_dir / "images" / f"{name}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        g = by_frame.get(frame)
        lines = [] if g is None else [f"0 {r.x:.6f} {r.y:.6f} {r.w:.6f} {r.h:.6f}" for r in g.itertuples()]
        (out_dir / "labels" / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        written += 1
    cap.release()
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default="configs/8calves.yaml")
    ap.add_argument("--test-stride", type=int, default=None)
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    d, prep = cfg["data"], cfg["data"]["prep_dir"]
    stride = args.test_stride or cfg["detector"]["test_stride"]

    data_yaml = build_yolo_dataset(d["root"] / d["frames_subdir"], prep / "yolo", cfg["split"])
    print(f"dataset YOLO: {data_yaml}")
    for part in cfg["split"]:
        print(f"  {part}: {len(list((prep / 'yolo' / part / 'images').glob('*.png')))} imagens")

    test_dir = prep / f"video_test_s{stride}"
    if (test_dir / "images").is_dir() and any((test_dir / "images").iterdir()):
        print(f"já existe: {test_dir} (apague para refazer)")
    else:
        n = write_test_frames(d["root"] / d["video"], d["root"] / d["annotations"], test_dir,
                              stride, d["width"], d["height"])
        print(f"frames de teste: {n} em {test_dir}")
    test_yaml = prep / f"data_test_s{stride}.yaml"
    test_yaml.write_text(yaml.safe_dump({"path": str(test_dir), "train": "images", "val": "images", "test": "images",
                                         "names": {0: "cow"}}, sort_keys=False), encoding="utf-8")
    print(f"yaml de teste: {test_yaml}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

