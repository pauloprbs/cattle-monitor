"""Galeria de erros ruminacao <-> deitado no test (para a análise qualitativa do E08).

    python scripts/error_gallery.py [--run B_finetune_center_s1] [--n 24] [--seed 0]

Sorteia n erros de cada sentido (real ruminacao -> predito deitado e o contrário) e n/2
acertos de cada classe para contraste. Cada célula é o recorte 224 px do quadro anotado,
com sample_id, vídeo e segundo. Usa results/<run>/predictions_test.csv.
Saída: results/figures/gallery_<run>_<tipo>.jpg e um CSV com os sorteados.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior.cbvd5 import CLASSES, read_samples_csv  # noqa: E402
from cattle_monitor.behavior.clips import load_strip  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402

RUM, LYING = CLASSES.index("ruminacao"), CLASSES.index("deitado")


def grid(images: list[Image.Image], captions: list[str], cols: int = 6, size: int = 224) -> Image.Image:
    rows = (len(images) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * size, rows * (size + 18)), "white")
    draw = ImageDraw.Draw(canvas)
    for i, (im, cap) in enumerate(zip(images, captions)):
        x, y = (i % cols) * size, (i // cols) * (size + 18)
        canvas.paste(im.resize((size, size)), (x, y))
        draw.text((x + 3, y + size + 2), cap, fill="black")
    return canvas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--run", default="B_finetune_center_s1")
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    cfg = load_config(args.config)
    prep, res = cfg["data"]["prep_dir"], cfg["results_dir"]
    window, crop = cfg["clip"]["window"], cfg["clip"]["crop"]
    rows = {r["sample_id"]: r for r in read_samples_csv(prep / "samples.csv")}
    with (res / args.run / "predictions_test.csv").open(newline="") as fh:
        preds = [(int(r["sample_id"]), int(r["pred"])) for r in csv.DictReader(fh)]

    groups = {
        "rum_pred_deitado": [s for s, p in preds if rows[s]["label"] == RUM and p == LYING],
        "deitado_pred_rum": [s for s, p in preds if rows[s]["label"] == LYING and p == RUM],
        "acertos": [s for s, p in preds if rows[s]["label"] == p and p in (RUM, LYING)],
    }
    rng = np.random.default_rng(args.seed)
    out_dir = res / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    picked = []
    for name, ids in groups.items():
        k = min(args.n, len(ids))
        sel = sorted(rng.choice(ids, k, replace=False).tolist())
        ims, caps = [], []
        for s in sel:
            frames = load_strip(prep / f"clips_w{window}_c{crop}" / f"{s}.jpg", window)
            ims.append(Image.fromarray(frames[window // 2]))
            r = rows[s]
            caps.append(f"#{s} v{r['video_id']} s{r['sec']} {r['class'][:3]}")
            picked.append({"grupo": name, "sample_id": s, "video_id": r["video_id"], "sec": r["sec"],
                           "real": r["class"], "causa": ""})
        path = out_dir / f"gallery_{args.run}_{name}.jpg"
        grid(ims, caps).save(path, quality=90)
        print(f"{name}: {len(ids)} no test, {k} na figura -> {path}")
    with (out_dir / f"gallery_{args.run}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(picked[0]))
        w.writeheader()
        w.writerows(picked)


if __name__ == "__main__":
    main()
