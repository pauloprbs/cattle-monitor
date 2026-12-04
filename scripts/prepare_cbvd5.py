"""Prepara o CBVD-5: amostras de classe única, divisão por vídeo e tiras JPEG dos clipes.

    python scripts/prepare_cbvd5.py --config configs/cbvd5.yaml [--num-workers 6] [--only-split]
    # janela longa (E08): 32 frames de 2 em 2 (2,5 s), recorte 112
    python scripts/prepare_cbvd5.py --window 32 --stride 2 --crop 112

Saídas em data.prep_dir: samples.csv, split_summary.txt, clips_w{window}[_s{stride}]_c{crop}/<sample_id>.jpg
É idempotente: tiras que já existem são puladas.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior.cbvd5 import (CLASSES, load_samples, read_samples_csv,  # noqa: E402
                                           split_by_video_blocks, write_samples_csv)
from cattle_monitor.behavior.clips import extract_video_clips  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402


def summarize(rows: list[dict]) -> str:
    by_split = defaultdict(Counter)
    vids = defaultdict(set)
    for r in rows:
        by_split[r["split"]][r["class"]] += 1
        vids[r["split"]].add(r["video_id"])
    out = [f"{'split':<6}{'vídeos':>7}{'amostras':>9}  " + "".join(f"{c:>12}" for c in CLASSES)]
    for split in ("train", "val", "test"):
        c = by_split[split]
        out.append(f"{split:<6}{len(vids[split]):>7}{sum(c.values()):>9}  " + "".join(f"{c[k]:>12}" for k in CLASSES))
    leak = (vids["train"] & vids["val"]) | (vids["train"] & vids["test"]) | (vids["val"] & vids["test"])
    out.append(f"vídeos em mais de um split: {len(leak)}")
    return "\n".join(out)


def clips_dirname(window: int, crop: int, stride: int = 1) -> str:
    return f"clips_w{window}_c{crop}" if stride == 1 else f"clips_w{window}_s{stride}_c{crop}"


def _work(video_path: str, samples: list[dict], out_dir: str, window: int, crop: int,
          stride: int) -> tuple[str, int]:
    return video_path, extract_video_clips(Path(video_path), samples, Path(out_dir), window, crop,
                                           stride=stride)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--num-workers", type=int, default=None)
    ap.add_argument("--only-split", action="store_true", help="só gera samples.csv, sem extrair clipes")
    ap.add_argument("--window", type=int, help="frames por clipe (padrão: clip.window do YAML)")
    ap.add_argument("--stride", type=int, default=1, help="passo entre frames do clipe")
    ap.add_argument("--crop", type=int, help="lado do recorte em pixels (padrão: clip.crop do YAML)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    root, prep = cfg["data"]["root"], cfg["data"]["prep_dir"]
    window, crop = args.window or cfg["clip"]["window"], args.crop or cfg["clip"]["crop"]

    samples = load_samples([root / f for f in cfg["data"]["ann_files"]])
    sp = cfg["split"]
    split_of = split_by_video_blocks([s.video_id for s in samples], sp["block_size"],
                                     tuple(sp["fractions"]), sp["seed"])
    write_samples_csv(prep / "samples.csv", samples, split_of)
    rows = read_samples_csv(prep / "samples.csv")
    summary = summarize(rows)
    (prep / "split_summary.txt").write_text(summary + "\n", encoding="utf-8")
    print(summary)
    if args.only_split:
        return

    out_dir = prep / clips_dirname(window, crop, args.stride)
    by_video = defaultdict(list)
    for r in rows:
        by_video[r["video_id"]].append(r)
    videos_dir = root / cfg["data"]["videos_subdir"]
    workers = args.num_workers or cfg["train"]["num_workers"]
    total, failed = 0, []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_work, str(videos_dir / f"{vid}.mp4"), rs, str(out_dir), window, crop, args.stride)
                for vid, rs in sorted(by_video.items())]
        for i, fut in enumerate(as_completed(futs), 1):
            try:
                _, n = fut.result()
                total += n
            except OSError as exc:
                failed.append(str(exc))
            if i % 50 == 0 or i == len(futs):
                print(f"{i}/{len(futs)} vídeos, {total} clipes novos", flush=True)
    print(f"clipes em {out_dir}; falhas: {len(failed)}")
    for f in failed:
        print("  ", f)


if __name__ == "__main__":
    main()
