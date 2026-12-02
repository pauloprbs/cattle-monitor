import json
import sqlite3

import pytest

from cattle_monitor import db
from cattle_monitor.buffer import CameraBuffer
from cattle_monitor.entities import BehaviorLabel, Tracklet


@pytest.fixture
def conn():
    c = db.connect(":memory:")
    db.add_camera(c, "cam01", name="comedouro", pitch_deg=45.0)
    yield c
    c.close()


def test_schema_has_tables(conn):
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"cameras", "tracklets", "identifications", "behaviors"} <= names


def test_tracklet_roundtrip(conn, detections):
    t = Tracklet("cam01", 0, [d for d in detections if d.track_id == 0])
    tid = db.add_tracklet(conn, t)
    row = conn.execute("SELECT * FROM tracklets WHERE id = ?", (tid,)).fetchone()
    assert row["n_frames"] == 40
    assert json.loads(row["bboxes_json"])[0] == [0, 10.0, 5.0, 90.0, 55.0]


def test_foreign_key_enforced(conn, detections):
    t = Tracklet("cam_inexistente", 0, detections[:1])
    with pytest.raises(sqlite3.IntegrityError):
        db.add_tracklet(conn, t)


def test_file_db(tmp_path):
    path = tmp_path / "sub" / "monitor.sqlite"
    db.connect(path).close()
    assert path.is_file()


def test_end_to_end_synthetic(conn, detections):
    """detecções -> buffer -> clip -> tracklet + ID + comportamento -> consulta."""
    buf = CameraBuffer("cam01", window=16, stride=16, max_age_frames=5)
    by_track = {}
    for d in detections:
        by_track.setdefault(d.track_id, []).append(d)
        clip = buf.push(d)
        if clip is None:
            continue
        own = [x for x in by_track[clip.track_id] if x.frame_idx in set(clip.frame_idxs)]
        tid = db.add_tracklet(conn, Tracklet("cam01", clip.track_id, own))
        db.add_identification(conn, tid, f"vaca_{clip.track_id}", 0.95, clip.t_start)
        db.add_behavior(conn, tid, BehaviorLabel(
            "cam01", clip.track_id, "comendo", 0.8, clip.t_start, clip.t_end))

    rows = db.behaviors_for(conn, "cam01")
    assert len(rows) == 3 * 2  # 40 frames, janela=passo=16 -> 2 clipes por vaca
    assert [r["t_start"] for r in rows] == sorted(r["t_start"] for r in rows)
    assert {r["animal_id"] for r in rows} == {"vaca_0", "vaca_1", "vaca_2"}
    assert db.behaviors_for(conn, "outra") == []
