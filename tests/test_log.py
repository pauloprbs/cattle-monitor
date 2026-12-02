import json
import logging

from cattle_monitor.log import setup_logging


def test_json_lines_with_extra(tmp_path):
    path = tmp_path / "logs" / "run.jsonl"
    setup_logging("INFO", json_file=path)
    log = logging.getLogger("cattle_monitor.test")
    log.info("clip emitido", extra={"camera_id": "cam01", "track_id": 3})
    log.debug("não deve aparecer")
    for h in logging.getLogger("cattle_monitor").handlers:
        h.close()  # fecha o arquivo (Windows não apaga tmp_path com arquivo aberto)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert rec["msg"] == "clip emitido"
    assert rec["level"] == "INFO"
    assert rec["logger"] == "cattle_monitor.test"
    assert rec["camera_id"] == "cam01" and rec["track_id"] == 3
    assert "ts" in rec


def test_setup_is_idempotent(tmp_path):
    setup_logging("INFO", json_file=tmp_path / "a.jsonl")
    logger = setup_logging("INFO", json_file=tmp_path / "b.jsonl")
    assert len(logger.handlers) == 2
    for h in logger.handlers:
        h.close()
