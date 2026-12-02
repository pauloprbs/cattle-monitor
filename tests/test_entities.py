import pytest

from cattle_monitor.entities import Detection, Tracklet


def test_detection_rejects_bad_bbox():
    with pytest.raises(ValueError):
        Detection("cam01", 0, 0.0, (10, 10, 5, 20), 0.9)


def test_detection_rejects_bad_score():
    with pytest.raises(ValueError):
        Detection("cam01", 0, 0.0, (0, 0, 5, 5), 1.5)


def test_tracklet_properties(detections):
    own = [d for d in detections if d.track_id == 1]
    t = Tracklet("cam01", 1, own)
    assert t.n_frames == 40
    assert t.t_start == 0.0
    assert t.t_end == pytest.approx(3.9)
