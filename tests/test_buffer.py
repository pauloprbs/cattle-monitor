import pytest

from cattle_monitor.buffer import CameraBuffer
from cattle_monitor.entities import Detection


def test_emits_sliding_windows(detections):
    buf = CameraBuffer("cam01", window=16, stride=8, max_age_frames=5)
    clips = [c for d in detections if (c := buf.push(d)) is not None]

    track0 = [c for c in clips if c.track_id == 0]
    # 40 frames, janela 16, passo 8: janelas terminando nos frames 15, 23, 31, 39.
    assert [c.frame_idxs[-1] for c in track0] == [15, 23, 31, 39]
    assert all(len(c.frame_idxs) == 16 for c in track0)
    assert track0[1].frame_idxs == list(range(8, 24))
    assert len(clips) == 3 * 4
    assert track0[0].crops is None


def test_stride_one_emits_every_frame_after_full(detections):
    buf = CameraBuffer("cam01", window=4, stride=1, max_age_frames=5)
    clips = [c for d in detections if d.track_id == 0 and (c := buf.push(d))]
    assert len(clips) == 40 - 4 + 1


def test_crops_are_kept():
    buf = CameraBuffer("cam01", window=2, stride=1, max_age_frames=5)
    d0 = Detection("cam01", 0, 0.0, (0, 0, 1, 1), 0.9, track_id=7)
    d1 = Detection("cam01", 1, 0.1, (0, 0, 1, 1), 0.9, track_id=7)
    assert buf.push(d0, crop="img0") is None
    assert buf.push(d1, crop="img1").crops == ["img0", "img1"]


def test_prune_removes_stale_tracks(detections):
    buf = CameraBuffer("cam01", window=16, stride=8, max_age_frames=5)
    for d in detections[:30]:  # frames 0..9 das 3 vacas
        buf.push(d)
    assert buf.prune(current_frame=12) == []
    assert sorted(buf.prune(current_frame=20)) == [0, 1, 2]
    assert len(buf) == 0


def test_rejects_wrong_camera_or_missing_track():
    buf = CameraBuffer("cam01", window=4, stride=1, max_age_frames=5)
    with pytest.raises(ValueError):
        buf.push(Detection("cam02", 0, 0.0, (0, 0, 1, 1), 0.9, track_id=1))
    with pytest.raises(ValueError):
        buf.push(Detection("cam01", 0, 0.0, (0, 0, 1, 1), 0.9))
