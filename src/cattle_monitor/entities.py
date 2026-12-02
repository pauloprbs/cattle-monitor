"""Tipos de dados do pipeline: detecção -> tracklet -> clipe -> comportamento."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

BBox = tuple[float, float, float, float]  # xyxy, em pixels


@dataclass(frozen=True)
class Detection:
    camera_id: str
    frame_idx: int
    timestamp: float
    bbox: BBox
    score: float
    track_id: int | None = None

    def __post_init__(self) -> None:
        x1, y1, x2, y2 = self.bbox
        if not (x2 > x1 and y2 > y1):
            raise ValueError(f"bbox inválido (esperado xyxy com x2>x1, y2>y1): {self.bbox}")
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score fora de [0, 1]: {self.score}")


@dataclass
class Tracklet:
    camera_id: str
    track_id: int
    detections: list[Detection] = field(default_factory=list)
    animal_id: str | None = None
    id_confidence: float | None = None

    @property
    def n_frames(self) -> int:
        return len(self.detections)

    @property
    def t_start(self) -> float:
        return self.detections[0].timestamp

    @property
    def t_end(self) -> float:
        return self.detections[-1].timestamp


@dataclass
class Clip:
    """Janela de N detecções consecutivas de um track: entrada do classificador."""

    camera_id: str
    track_id: int
    frame_idxs: list[int]
    bboxes: list[BBox]
    t_start: float
    t_end: float
    crops: list[Any] | None = None  # imagens recortadas (ex.: arrays 224x224), opcional


@dataclass(frozen=True)
class BehaviorLabel:
    camera_id: str
    track_id: int
    label: str  # conjunto de classes ainda a definir (CBVD-5 x TCC)
    confidence: float
    t_start: float
    t_end: float
    source: str = "model"  # "model" ou "manual"
