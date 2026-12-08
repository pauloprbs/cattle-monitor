"""Roda trackers sobre detecções em cache e mede MOTA, IDF1, HOTA e trocas de ID no 8-Calves.

    python scripts/eval_tracking.py --dets gt                        # oráculo: caixas anotadas
    python scripts/eval_tracking.py --dets yolo11n                   # dets_yolo11n.npz do detect_video.py
    python scripts/eval_tracking.py --dets yolo11n --trackers bytetrack --set track_buffer=60 --tag _buf60

Cada execução acrescenta (ou substitui) linhas em results/tracking/runs.jsonl e regenera
results/tracking.md com todas elas. As trilhas ficam em <prep_dir>/tracks_<dets>_<tracker><tag>.npz.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.tracking.calves import frames_by_index, load_annotations, load_config  # noqa: E402
from cattle_monitor.tracking.metrics import clear_mot, hota  # noqa: E402
from cattle_monitor.tracking.trackers import make_tracker, run_tracker  # noqa: E402

COLS = [("dets", "detecções"), ("tracker", "tracker"), ("tag", "variante"), ("hota", "HOTA"),
        ("deta", "DetA"), ("assa", "AssA"), ("mota", "MOTA"), ("idf1", "IDF1"),
        ("num_switches", "trocas de ID"), ("idsw_per_hour", "trocas/h"), ("recall", "recall"),
        ("precision", "precisão"), ("start_frame", "do frame"), ("num_frames", "frames")]


def parse_sets(items: list[str]) -> dict:
    return {k: yaml.safe_load(v) for k, v in (s.split("=", 1) for s in items)}


def load_dets(prep: Path, name: str, gt: list[np.ndarray]) -> list[np.ndarray]:
    """Por frame: [x0, y0, x1, y1, conf]. 'gt' usa as caixas anotadas com conf 1."""
    if name == "gt":
        return [np.hstack([g[:, 1:5], np.ones((len(g), 1))]) for g in gt]
    z = np.load(prep / f"dets_{name}.npz")
    n = int(z["n_frames"])
    out = [np.zeros((0, 5))] * len(gt)
    rows = np.hstack([z["xyxy"], z["conf"][:, None]]).astype(float)
    order = np.argsort(z["frame"], kind="stable")
    frames, rows = z["frame"][order], rows[order]
    bounds = np.searchsorted(frames, np.arange(1, n + 2))
    for f in range(min(n, len(gt))):
        out[f] = rows[bounds[f]:bounds[f + 1]]
    return out


def fmt(v, key):
    if isinstance(v, str):
        return v or "—"
    if key in ("num_switches", "num_frames", "start_frame"):
        return f"{int(v)}"
    if key == "idsw_per_hour":
        return f"{v:.0f}"
    return f"{v:.3f}".replace(".", ",")


def write_table(rows: list[dict], path: Path) -> None:
    lines = ["# Tracking no 8-Calves (vídeo de 1 h, 67.760 frames, 8 bezerras)", "",
             "Casamento com a verdade por IoU >= 0,5 (MOTA, IDF1, trocas). HOTA: média em alfa "
             "0,05–0,95 (algoritmo do TrackEval). `gt` = caixas anotadas como detecções (oráculo: "
             "só o erro de associação).", "",
             "| " + " | ".join(h for _, h in COLS) + " |", "|" + "---|" * len(COLS)]
    for r in rows:
        lines.append("| " + " | ".join(fmt(r.get(k, ""), k) for k, _ in COLS) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default="configs/8calves.yaml")
    ap.add_argument("--dets", required=True, help="'gt' ou o nome usado no detect_video.py")
    ap.add_argument("--trackers", nargs="+", default=["bytetrack", "botsort"])
    ap.add_argument("--set", nargs="*", default=[], help="overrides do tracker, ex.: track_buffer=60")
    ap.add_argument("--tag", default="")
    ap.add_argument("--max-frames", type=int, default=None, help="só os primeiros N frames (ajuste/teste rápido)")
    ap.add_argument("--start-frame", type=int, default=1,
                    help="avalia de START até o fim (o tracker começa do zero ali); ex.: 13553 = últimos 80%%")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    d, prep = cfg["data"], cfg["data"]["prep_dir"]
    ann = load_annotations(d["root"] / d["annotations"], d["width"], d["height"])
    n_frames = int(ann["frame"].max())
    if args.max_frames:
        n_frames = min(n_frames, args.max_frames)
    gt = frames_by_index(ann, n_frames, ["id", "x0", "y0", "x1", "y1"])
    dets = load_dets(prep, args.dets, gt)
    gt, dets = gt[args.start_frame - 1:], dets[args.start_frame - 1:]
    overrides = parse_sets(args.set)

    out_dir = cfg["results_dir"] / "tracking"
    out_dir.mkdir(parents=True, exist_ok=True)
    runs_file = out_dir / "runs.jsonl"
    rows = [json.loads(line) for line in runs_file.read_text(encoding="utf-8").splitlines()] \
        if runs_file.is_file() else []

    for name in args.trackers:
        t0 = time.time()
        tracks = run_tracker(make_tracker(name, **overrides), dets)
        t_track = time.time() - t0
        m = clear_mot(gt, tracks, cfg["tracking"]["iou_eval"])
        m.update(hota(gt, tracks))
        hours = len(gt) / d["fps"] / 3600
        row = {"dets": args.dets, "tracker": name, "tag": args.tag, "overrides": overrides,
               "start_frame": args.start_frame,
               **m, "idsw_per_hour": m["num_switches"] / hours, "track_seconds": t_track}
        print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}))
        key = (args.dets, name, args.tag)
        rows = [r for r in rows if (r["dets"], r["tracker"], r["tag"]) != key] + [row]
        tid = np.concatenate([np.full(len(t), f + args.start_frame) for f, t in enumerate(tracks)])
        np.savez_compressed(prep / f"tracks_{args.dets}_{name}{args.tag}.npz",
                            frame=tid.astype(np.int32), rows=np.concatenate(tracks).astype(np.float32))

    if not args.max_frames:
        runs_file.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        write_table(rows, cfg["results_dir"] / "tracking.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
