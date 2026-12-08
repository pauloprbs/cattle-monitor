"""Leitura do 8-Calves: anotações do vídeo, divisão oficial do detector e dataset YOLO."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from cattle_monitor.behavior.config import resolve

SESSION_RE = re.compile(r"^((?:am|pm)feed_\d+_\d+)_\d+$")


def load_config(path: str | Path) -> dict:
    with resolve(path).open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    for key in ("root", "prep_dir"):
        cfg["data"][key] = resolve(cfg["data"][key])
    cfg["results_dir"] = resolve(cfg["results_dir"])
    return cfg


def yolo_to_xyxy(df: pd.DataFrame, width: int, height: int) -> pd.DataFrame:
    """Converte colunas YOLO normalizadas (x, y centro; w, h) em pixels x0, y0, x1, y1."""
    x, y, w, h = df["x"] * width, df["y"] * height, df["w"] * width, df["h"] * height
    return pd.DataFrame({"x0": x - w / 2, "y0": y - h / 2, "x1": x + w / 2, "y1": y + h / 2})


def load_annotations(pkl: Path, width: int, height: int) -> pd.DataFrame:
    """Anotações do vídeo: uma linha por caixa, colunas frame, id, x0, y0, x1, y1 (pixels).

    frame é o frame_id original (começa em 1), id é a identidade da bezerra (1-8)."""
    raw = pd.read_pickle(pkl)
    out = yolo_to_xyxy(raw, width, height)
    out.insert(0, "id", raw["tracklet_id"].astype(int).to_numpy())
    out.insert(0, "frame", raw["frame_id"].astype(int).to_numpy())
    return out.sort_values(["frame", "id"]).reset_index(drop=True)


def session_of(stem: str) -> str | None:
    """'amfeed_2_3_16102371' -> 'amfeed_2_3'; None se o nome não seguir o padrão."""
    m = SESSION_RE.match(stem)
    return m.group(1) if m else None


def split_frames(frames_dir: Path, split: dict[str, list[str]]) -> dict[str, list[Path]]:
    """Agrupa as imagens anotadas à mão por partição, pela sessão no nome do arquivo."""
    where = {s: part for part, sessions in split.items() for s in sessions}
    out: dict[str, list[Path]] = {part: [] for part in split}
    for img in sorted(frames_dir.glob("*.png")):
        part = where.get(session_of(img.stem))
        if part is not None:
            out[part].append(img)
    return out


def build_yolo_dataset(frames_dir: Path, out_dir: Path, split: dict[str, list[str]]) -> Path:
    """Copia imagens e rótulos para out_dir/<part>/{images,labels} e escreve data.yaml."""
    groups = split_frames(frames_dir, split)
    for part, imgs in groups.items():
        for sub in ("images", "labels"):
            (out_dir / part / sub).mkdir(parents=True, exist_ok=True)
        for img in imgs:
            shutil.copy2(img, out_dir / part / "images" / img.name)
            label = img.with_suffix(".txt")
            if label.is_file():
                shutil.copy2(label, out_dir / part / "labels" / label.name)
    data_yaml = out_dir / "data.yaml"
    spec = {"path": str(out_dir), "names": {0: "cow"}}
    spec.update({part: f"{part}/images" for part in groups})
    data_yaml.write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
    return data_yaml


def frames_by_index(df: pd.DataFrame, n_frames: int, cols: list[str]) -> list[np.ndarray]:
    """Lista indexada por frame (1..n_frames -> posição 0..n-1) com os arrays das colunas."""
    out = [np.zeros((0, len(cols)))] * n_frames
    for frame, g in df.groupby("frame"):
        if 1 <= frame <= n_frames:
            out[frame - 1] = g[cols].to_numpy(dtype=float)
    return out
