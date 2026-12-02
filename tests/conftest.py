"""Gerador de detecções sintéticas: N vacas andando em linha reta numa câmera."""

import pytest

from cattle_monitor.entities import Detection


def synthetic_detections(camera_id="cam01", n_cows=3, n_frames=40, fps=10.0):
    """Lista de detecções ordenada por frame; cada vaca anda +2 px/frame em x."""
    dets = []
    for f in range(n_frames):
        for cow in range(n_cows):
            x1 = 10.0 + 2.0 * f
            y1 = 100.0 * cow + 5.0
            dets.append(Detection(
                camera_id=camera_id, frame_idx=f, timestamp=f / fps,
                bbox=(x1, y1, x1 + 80.0, y1 + 50.0), score=0.9, track_id=cow,
            ))
    return dets


@pytest.fixture
def detections():
    return synthetic_detections()
