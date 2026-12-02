"""Carrega o YAML de configuração e resolve caminhos relativos à raiz do repo."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]


def resolve(path: str | Path) -> Path:
    p = Path(path).expanduser()
    return p if p.is_absolute() else REPO_ROOT / p


def load_config(path: str | Path) -> dict:
    with resolve(path).open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    for key in ("root", "prep_dir"):
        cfg["data"][key] = resolve(cfg["data"][key])
    cfg["results_dir"] = resolve(cfg["results_dir"])
    return cfg
