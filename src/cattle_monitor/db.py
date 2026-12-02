"""Persistência mínima em SQLite: cameras, tracklets, identifications, behaviors."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .entities import BehaviorLabel, Tracklet

SCHEMA = """
CREATE TABLE IF NOT EXISTS cameras (
    id        TEXT PRIMARY KEY,
    name      TEXT,
    pitch_deg REAL,
    notes     TEXT
);
CREATE TABLE IF NOT EXISTS tracklets (
    id          INTEGER PRIMARY KEY,
    camera_id   TEXT NOT NULL REFERENCES cameras(id),
    track_id    INTEGER NOT NULL,
    t_start     REAL NOT NULL,
    t_end       REAL NOT NULL,
    n_frames    INTEGER NOT NULL,
    bboxes_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identifications (
    id          INTEGER PRIMARY KEY,
    tracklet_id INTEGER NOT NULL REFERENCES tracklets(id),
    animal_id   TEXT NOT NULL,
    confidence  REAL NOT NULL,
    timestamp   REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS behaviors (
    id          INTEGER PRIMARY KEY,
    tracklet_id INTEGER NOT NULL REFERENCES tracklets(id),
    label       TEXT NOT NULL,
    confidence  REAL NOT NULL,
    t_start     REAL NOT NULL,
    t_end       REAL NOT NULL,
    source      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tracklets_camera ON tracklets(camera_id, track_id);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    """Abre (ou cria) o banco e garante o schema. Use ":memory:" nos testes."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def add_camera(conn: sqlite3.Connection, camera_id: str, name: str | None = None,
               pitch_deg: float | None = None, notes: str | None = None) -> None:
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO cameras (id, name, pitch_deg, notes) VALUES (?, ?, ?, ?)",
            (camera_id, name, pitch_deg, notes),
        )


def add_tracklet(conn: sqlite3.Connection, tracklet: Tracklet) -> int:
    if not tracklet.detections:
        raise ValueError("tracklet vazio")
    bboxes = [[d.frame_idx, *d.bbox] for d in tracklet.detections]
    with conn:
        cur = conn.execute(
            "INSERT INTO tracklets (camera_id, track_id, t_start, t_end, n_frames, bboxes_json)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (tracklet.camera_id, tracklet.track_id, tracklet.t_start, tracklet.t_end,
             tracklet.n_frames, json.dumps(bboxes)),
        )
    return int(cur.lastrowid)


def add_identification(conn: sqlite3.Connection, tracklet_id: int, animal_id: str,
                       confidence: float, timestamp: float) -> int:
    with conn:
        cur = conn.execute(
            "INSERT INTO identifications (tracklet_id, animal_id, confidence, timestamp)"
            " VALUES (?, ?, ?, ?)",
            (tracklet_id, animal_id, confidence, timestamp),
        )
    return int(cur.lastrowid)


def add_behavior(conn: sqlite3.Connection, tracklet_id: int, behavior: BehaviorLabel) -> int:
    with conn:
        cur = conn.execute(
            "INSERT INTO behaviors (tracklet_id, label, confidence, t_start, t_end, source)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (tracklet_id, behavior.label, behavior.confidence, behavior.t_start,
             behavior.t_end, behavior.source),
        )
    return int(cur.lastrowid)


def behaviors_for(conn: sqlite3.Connection, camera_id: str) -> list[sqlite3.Row]:
    """Comportamentos de uma câmera, em ordem temporal, com track e animal (se houver)."""
    return conn.execute(
        """
        SELECT t.camera_id, t.track_id, b.label, b.confidence, b.t_start, b.t_end, b.source,
               (SELECT i.animal_id FROM identifications i WHERE i.tracklet_id = t.id
                ORDER BY i.confidence DESC LIMIT 1) AS animal_id
        FROM behaviors b JOIN tracklets t ON t.id = b.tracklet_id
        WHERE t.camera_id = ?
        ORDER BY b.t_start
        """,
        (camera_id,),
    ).fetchall()
