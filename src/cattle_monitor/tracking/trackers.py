"""Roda os trackers do Ultralytics (ByteTrack, BoT-SORT) sobre detecções já calculadas.

Separar detecção e associação deixa comparar trackers e configurações sem refazer a
inferência, e usar as caixas anotadas como detecções perfeitas (oráculo).
"""

from __future__ import annotations

import numpy as np


class Detections:
    """O mínimo da interface de ultralytics Boxes que o BYTETracker usa."""

    def __init__(self, xyxy: np.ndarray, conf: np.ndarray, cls: np.ndarray | None = None):
        self.xyxy = np.asarray(xyxy, dtype=np.float32).reshape(-1, 4)
        self.conf = np.asarray(conf, dtype=np.float32).reshape(-1)
        self.cls = np.zeros(len(self.conf), np.float32) if cls is None else np.asarray(cls, np.float32)

    @property
    def xywh(self) -> np.ndarray:
        b = self.xyxy
        return np.stack([(b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2,
                         b[:, 2] - b[:, 0], b[:, 3] - b[:, 1]], axis=1)

    def __len__(self) -> int:
        return len(self.conf)

    def __getitem__(self, idx) -> "Detections":
        return Detections(self.xyxy[idx], self.conf[idx], self.cls[idx])


def make_tracker(name: str, **overrides):
    """'bytetrack' ou 'botsort' com os defaults do Ultralytics, mais overrides.
    track_buffer é contado em frames (30 = 1,5 s a 20 fps).

    BoT-SORT: câmera fixa, então a compensação de movimento (GMC) fica desligada por
    padrão; ReID desligado (o Ultralytics usaria features do detector)."""
    from ultralytics.utils import YAML, IterableSimpleNamespace
    from ultralytics.utils.checks import check_yaml

    cfg = YAML.load(check_yaml(f"{name}.yaml"))
    if name == "botsort":
        cfg.update(gmc_method="none", with_reid=False)
    cfg.update(overrides)
    args = IterableSimpleNamespace(**cfg)
    if name == "bytetrack":
        from ultralytics.trackers.byte_tracker import BYTETracker
        return BYTETracker(args)
    if name == "botsort":
        from ultralytics.trackers.bot_sort import BOTSORT
        return BOTSORT(args)
    raise ValueError(f"tracker desconhecido: {name}")


def run_tracker(tracker, dets: list[np.ndarray]) -> list[np.ndarray]:
    """dets: por frame, array [x0, y0, x1, y1, conf]. Devolve por frame [id, x0, y0, x1, y1]."""
    out = []
    for d in dets:
        res = tracker.update(Detections(d[:, :4], d[:, 4]))
        res = np.asarray(res, dtype=float)
        # linha de saída: x0, y0, x1, y1, track_id, score, cls, idx
        out.append(res[:, [4, 0, 1, 2, 3]] if res.size else np.zeros((0, 5)))
    return out
