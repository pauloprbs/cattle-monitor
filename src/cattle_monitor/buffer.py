"""Buffer circular por câmera: acumula as N detecções mais recentes de cada track
e emite um Clip a cada `stride` frames quando a janela está cheia."""

from __future__ import annotations

from collections import deque
from typing import Any

from .entities import Clip, Detection


class CameraBuffer:
    def __init__(self, camera_id: str, window: int, stride: int, max_age_frames: int) -> None:
        if window < 1 or stride < 1 or max_age_frames < 0:
            raise ValueError("window e stride devem ser >= 1; max_age_frames >= 0")
        self.camera_id = camera_id
        self.window = window
        self.stride = stride
        self.max_age_frames = max_age_frames
        self._items: dict[int, deque[tuple[Detection, Any]]] = {}
        self._since_emit: dict[int, int] = {}

    def __len__(self) -> int:
        return len(self._items)

    @property
    def track_ids(self) -> list[int]:
        return list(self._items)

    def push(self, det: Detection, crop: Any = None) -> Clip | None:
        if det.camera_id != self.camera_id:
            raise ValueError(f"detecção da câmera {det.camera_id!r} no buffer de {self.camera_id!r}")
        if det.track_id is None:
            raise ValueError("detecção sem track_id")

        tid = det.track_id
        buf = self._items.setdefault(tid, deque(maxlen=self.window))
        buf.append((det, crop))
        # Começa em stride-1 para emitir logo que a primeira janela enche.
        self._since_emit[tid] = self._since_emit.get(tid, self.stride - 1) + 1

        if len(buf) < self.window or self._since_emit[tid] < self.stride:
            return None
        self._since_emit[tid] = 0
        return self._make_clip(tid, buf)

    def prune(self, current_frame: int) -> list[int]:
        """Remove tracks sem detecção há mais de max_age_frames. Retorna os removidos."""
        stale = [
            tid for tid, buf in self._items.items()
            if current_frame - buf[-1][0].frame_idx > self.max_age_frames
        ]
        for tid in stale:
            del self._items[tid]
            del self._since_emit[tid]
        return stale

    def _make_clip(self, tid: int, buf: deque[tuple[Detection, Any]]) -> Clip:
        dets = [d for d, _ in buf]
        crops = [c for _, c in buf]
        return Clip(
            camera_id=self.camera_id,
            track_id=tid,
            frame_idxs=[d.frame_idx for d in dets],
            bboxes=[d.bbox for d in dets],
            t_start=dets[0].timestamp,
            t_end=dets[-1].timestamp,
            crops=crops if any(c is not None for c in crops) else None,
        )
