"""Testes do módulo de tracking (8-Calves): leitura, divisão, métricas e trackers."""

import numpy as np
import pandas as pd
import pytest

from cattle_monitor.tracking.calves import (
    build_yolo_dataset, frames_by_index, load_annotations, session_of, split_frames,
)
from cattle_monitor.tracking.metrics import clear_mot, hota, iou_matrix


def _walk(n_frames=40, n_obj=3, swap_at=None, drop=None):
    """Objetos andando em linha reta; opcionalmente troca os IDs 1 e 2 a partir de swap_at."""
    gt, tr = [], []
    for f in range(n_frames):
        rows = [[i + 1, 10 + 3 * f, 50 * i, 40 + 3 * f, 50 * i + 30] for i in range(n_obj)]
        g = np.array(rows, float)
        t = g.copy()
        if swap_at is not None and f >= swap_at:
            t[[0, 1], 0] = t[[1, 0], 0]
        if drop is not None and f in drop:
            t = t[1:]
        gt.append(g)
        tr.append(t)
    return gt, tr


def test_iou_matrix():
    a = np.array([[0, 0, 10, 10]], float)
    b = np.array([[0, 0, 10, 10], [5, 0, 15, 10], [20, 20, 30, 30]], float)
    np.testing.assert_allclose(iou_matrix(a, b), [[1.0, 50 / 150, 0.0]])
    assert iou_matrix(a, np.zeros((0, 4))).shape == (1, 0)


def test_perfect_tracker_scores_one():
    gt, tr = _walk()
    m = clear_mot(gt, tr)
    assert m["mota"] == pytest.approx(1.0) and m["idf1"] == pytest.approx(1.0)
    assert m["num_switches"] == 0
    h = hota(gt, tr)
    assert h["hota"] == pytest.approx(1.0) and h["assa"] == pytest.approx(1.0)


def test_id_swap_hurts_association_not_detection():
    gt, tr = _walk(swap_at=20)
    m = clear_mot(gt, tr)
    assert m["num_switches"] == 2
    assert m["idf1"] < 1.0
    h = hota(gt, tr)
    assert h["deta"] == pytest.approx(1.0)
    assert h["assa"] < 1.0 and h["hota"] < 1.0


def test_missed_boxes_hurt_detection():
    gt, tr = _walk(drop=set(range(10)))
    m = clear_mot(gt, tr)
    assert m["num_misses"] == 10 and m["num_false_positives"] == 0
    h = hota(gt, tr)
    assert h["deta"] == pytest.approx(110 / 120)


def test_hota_known_value_single_object():
    # 1 objeto, 4 frames; o tracker usa o ID 7 nos 2 primeiros e o 8 nos 2 últimos.
    gt = [np.array([[1, 0, 0, 10, 10]], float)] * 4
    tr = [np.array([[7, 0, 0, 10, 10]], float)] * 2 + [np.array([[8, 0, 0, 10, 10]], float)] * 2
    h = hota(gt, tr)
    # DetA = 1; cada par casado tem A = 2 / (4 + 2 - 2) = 0,5 -> AssA = 0,5
    assert h["deta"] == pytest.approx(1.0)
    assert h["assa"] == pytest.approx(0.5)
    assert h["hota"] == pytest.approx(np.sqrt(0.5))


def test_session_and_split(tmp_path):
    assert session_of("amfeed_2_3_16102371") == "amfeed_2_3"
    assert session_of("pmfeed_4_3_1") == "pmfeed_4_3"
    assert session_of("frame_00001") is None
    frames = tmp_path / "frames"
    frames.mkdir()
    for stem in ["amfeed_2_3_1", "amfeed_4_3_2", "pmfeed_4_3_3"]:
        (frames / f"{stem}.png").write_bytes(b"x")
        (frames / f"{stem}.txt").write_text("0 0.5 0.5 0.1 0.1\n")
    split = {"train": ["amfeed_2_3"], "val": ["amfeed_4_3"]}
    groups = split_frames(frames, split)
    assert [p.stem for p in groups["train"]] == ["amfeed_2_3_1"]
    assert [p.stem for p in groups["val"]] == ["amfeed_4_3_2"]
    data_yaml = build_yolo_dataset(frames, tmp_path / "yolo", split)
    assert (tmp_path / "yolo" / "train" / "labels" / "amfeed_2_3_1.txt").is_file()
    assert not list((tmp_path / "yolo").rglob("pmfeed_4_3_3*"))
    assert "val: val/images" in data_yaml.read_text()


def test_load_annotations_and_frames(tmp_path):
    raw = pd.DataFrame({"class": [0, 0, 0], "x": [0.5, 0.25, 0.5], "y": [0.5, 0.5, 0.5],
                        "w": [0.1, 0.1, 0.1], "h": [0.2, 0.2, 0.2], "conf": [0.9] * 3,
                        "tracklet_id": [2, 1, 2], "frame_id": [1, 1, 3]})
    pkl = tmp_path / "ann.pkl"
    raw.to_pickle(pkl)
    df = load_annotations(pkl, width=800, height=600)
    assert list(df.columns) == ["frame", "id", "x0", "y0", "x1", "y1"]
    first = df.iloc[0]
    assert (first.frame, first.id) == (1, 1)
    assert first.x0 == pytest.approx(160) and first.y1 == pytest.approx(360)
    per = frames_by_index(df, n_frames=3, cols=["id", "x0", "y0", "x1", "y1"])
    assert [len(p) for p in per] == [2, 0, 1]  # frame 2 vazio continua no lugar certo


def test_bytetrack_keeps_ids_on_clean_detections():
    pytest.importorskip("ultralytics")
    from cattle_monitor.tracking.trackers import make_tracker, run_tracker

    gt, _ = _walk(n_frames=30)
    dets = [np.hstack([g[:, 1:5], np.full((len(g), 1), 0.9)]) for g in gt]
    for name in ("bytetrack", "botsort"):
        out = run_tracker(make_tracker(name), dets)
        m = clear_mot(gt, out)
        assert m["num_switches"] == 0, name
        assert m["idf1"] > 0.9, name
