import numpy as np

from cattle_monitor.behavior.cbvd5 import CLASSES
from cattle_monitor.behavior.tracks import iou, link_tracks, smooth
from cattle_monitor.behavior.two_stage import tune_threshold

RUM, LYING = CLASSES.index("ruminacao"), CLASSES.index("deitado")


def box(video, sec, x, y=0.1, w=0.1):
    return {"video_id": video, "sec": sec, "x1": x, "y1": y, "x2": x + w, "y2": y + w}


def test_iou():
    assert iou((0, 0, 1, 1), (0, 0, 1, 1)) == 1.0
    assert iou((0, 0, 1, 1), (2, 2, 3, 3)) == 0.0


def test_link_tracks_two_animals_and_gap():
    rows = [box(1, 2, 0.1), box(1, 2, 0.6), box(1, 3, 0.11), box(1, 3, 0.61),
            box(1, 5, 0.1),            # pulou o segundo 4: trilha nova
            box(2, 2, 0.1)]            # outro vídeo: trilha nova
    t = link_tracks(rows)
    assert t[0] == t[2] and t[1] == t[3] and t[0] != t[1]
    assert len(set(t)) == 4


def test_link_tracks_one_box_per_track_per_second():
    rows = [box(1, 2, 0.1), box(1, 3, 0.1), box(1, 3, 0.1)]
    t = link_tracks(rows)
    assert t[1] == t[0] and t[2] != t[0]


def test_smooth_radius():
    p = np.array([0.0, 1.0, 1.0, 0.0])
    tr = np.array([0, 0, 0, 1])
    secs = np.array([2, 3, 4, 2])
    np.testing.assert_allclose(smooth(p, tr, secs, 0), p)
    np.testing.assert_allclose(smooth(p, tr, secs, None), [2 / 3, 2 / 3, 2 / 3, 0.0])
    np.testing.assert_allclose(smooth(p, tr, secs, 1), [0.5, 2 / 3, 1.0, 0.0])
    p2 = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, 1.0], [1.0, 0.0]])
    assert smooth(p2, tr, secs, None).shape == (4, 2)


def test_tune_threshold_finds_separating_value():
    s1 = np.array([RUM, RUM, LYING, LYING])
    p_rum = np.array([0.9, 0.7, 0.6, 0.1])
    y = np.array([RUM, RUM, LYING, LYING])
    thr, f1 = tune_threshold(s1, p_rum, y)
    assert 0.6 < thr <= 0.7 and f1 == 0.4  # 2 de 5 classes presentes, F1 1,0 em cada
