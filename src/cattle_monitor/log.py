"""Logging estruturado (uma linha JSON por evento), só stdlib.

Uso:
    setup_logging("INFO", json_file=Path("logs/run.jsonl"))
    log = logging.getLogger("cattle_monitor.buffer")
    log.info("clip emitido", extra={"camera_id": "cam01", "track_id": 3})
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Atributos padrão de LogRecord; o resto veio de extra= e vai para o JSON.
_STD_ATTRS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key, value in vars(record).items():
            if key not in _STD_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(level: str | int = "INFO", json_file: Path | None = None) -> logging.Logger:
    """Configura o logger 'cattle_monitor' (stderr + arquivo .jsonl opcional).
    Idempotente: chamar de novo substitui os handlers."""
    logger = logging.getLogger("cattle_monitor")
    logger.setLevel(level)
    logger.propagate = False
    for h in list(logger.handlers):
        logger.removeHandler(h)
        h.close()

    fmt = JsonFormatter()
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    if json_file is not None:
        json_file = Path(json_file)
        json_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(json_file, encoding="utf-8"))
    for h in handlers:
        h.setFormatter(fmt)
        logger.addHandler(h)
    return logger
