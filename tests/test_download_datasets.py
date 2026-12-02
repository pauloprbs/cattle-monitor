"""Testes do port do download (sem rede)."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "download_datasets.py"
spec = importlib.util.spec_from_file_location("download_datasets", SCRIPT)
dd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dd)


@pytest.mark.parametrize("fn", [dd.download_8calves, dd.download_cbvd5])
def test_skips_when_tool_missing(fn, tmp_path, monkeypatch):
    monkeypatch.setattr(dd.shutil, "which", lambda *a, **k: None)
    assert fn(tmp_path) == dd.SKIPPED
    assert not (tmp_path / "cbvd-5").exists()


def test_beca_skips_when_api_fails(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError("sem rede")

    monkeypatch.setattr(dd.urllib.request, "urlopen", boom)
    assert dd.download_beca(tmp_path) == dd.SKIPPED


@pytest.mark.parametrize(
    "payload, expected",
    [
        ([{"name": "BECA.zip", "download_url": "https://x/1"}], [("BECA.zip", "https://x/1")]),
        ([{"name": "../evil.zip", "download_url": "https://x/2"}], [("evil.zip", "https://x/2")]),
        ([{"name": "sem_url"}], []),
        ({"message": "not found"}, []),
        ([], []),
        (None, []),
    ],
)
def test_parse_figshare_files(payload, expected):
    assert dd.parse_figshare_files(payload) == expected


def test_main_reports_failure(tmp_path, monkeypatch):
    def fail(_):
        raise OSError("x")

    monkeypatch.setitem(dd.DOWNLOADERS, "beca", fail)
    assert dd.main(["beca", "--data-dir", str(tmp_path)]) == 1
