"""E09: trilhas por IoU entre segundos consecutivos do mesmo vídeo e suavização das
probabilidades ao longo da trilha.

No CBVD-5 não há identidade do animal (person_id é sempre 1), mas as caixas anotadas de
segundos consecutivos do mesmo animal se sobrepõem muito; um encadeamento guloso por IoU
faz o papel de um tracker simples sobre as anotações.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np


def iou(a, b) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def link_tracks(rows: list[dict], iou_threshold: float = 0.5) -> np.ndarray:
    """rows: dicts com video_id, sec, x1, y1, x2, y2. Retorna um id de trilha por linha
    (mesma ordem). Cada caixa continua a trilha do segundo anterior com maior IoU acima
    do limiar (guloso, uma caixa por trilha por segundo); senão abre uma trilha nova."""
    track = np.full(len(rows), -1, dtype=int)
    by_video: dict = defaultdict(lambda: defaultdict(list))
    for i, r in enumerate(rows):
        by_video[r["video_id"]][r["sec"]].append(i)
    next_id = 0
    for secs in by_video.values():
        prev: list[int] = []  # índices das linhas do segundo anterior
        prev_sec = None
        for sec in sorted(secs):
            if prev_sec is None or sec != prev_sec + 1:
                prev = []
            free = list(prev)
            for i in secs[sec]:
                box = tuple(rows[i][k] for k in ("x1", "y1", "x2", "y2"))
                best, best_iou = None, iou_threshold
                for j in free:
                    v = iou(tuple(rows[j][k] for k in ("x1", "y1", "x2", "y2")), box)
                    if v > best_iou:
                        best, best_iou = j, v
                if best is None:
                    track[i] = next_id
                    next_id += 1
                else:
                    track[i] = track[best]
                    free.remove(best)
            prev, prev_sec = secs[sec], sec
    return track


def smooth(probs: np.ndarray, track_ids: np.ndarray, secs, radius: int | None) -> np.ndarray:
    """Média das probabilidades das amostras da mesma trilha a no máximo `radius` segundos
    (radius=None: a trilha inteira; radius=0: sem suavização). probs: (N,) ou (N, C)."""
    probs = np.asarray(probs, dtype=float)
    if radius == 0:
        return probs.copy()
    secs = np.asarray(secs)
    out = np.empty_like(probs)
    for t in np.unique(track_ids):
        idx = np.flatnonzero(track_ids == t)
        for i in idx:
            near = idx if radius is None else idx[np.abs(secs[idx] - secs[i]) <= radius]
            out[i] = probs[near].mean(axis=0)
    return out
