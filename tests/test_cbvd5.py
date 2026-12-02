import pytest

from cattle_monitor.behavior.cbvd5 import (CLASSES, load_samples, map_label, read_samples_csv,
                                           split_by_video_blocks, write_samples_csv)


@pytest.mark.parametrize("acts, expected", [
    ({1, 3}, "alimentacao"),
    ({2, 3}, "alimentacao"),
    ({1, 4}, "bebendo"),
    ({4}, "bebendo"),
    ({2, 5}, "ruminacao"),
    ({1, 5}, "ruminacao"),
    ({2}, "deitado"),
    ({1}, "em_pe"),
    ({1, 2}, None),
])
def test_map_label(acts, expected):
    got = map_label(acts)
    assert (CLASSES[got] if got is not None else None) == expected


AVA = """\
618,2,0.45,0.35,0.62,0.68,1,1
618,2,0.45,0.35,0.62,0.68,5,1
618,2,0.79,0.48,0.89,0.83,2,1
618,3,0.10,0.10,0.20,0.20,1,1
618,3,0.10,0.10,0.20,0.20,2,1
"""


def test_load_samples_groups_boxes(tmp_path):
    p1, p2 = tmp_path / "train.csv", tmp_path / "val.csv"
    p1.write_text(AVA)
    p2.write_text("618,2,0.79,0.48,0.89,0.83,2,1\n")  # duplicata entre arquivos
    samples = load_samples([p1, p2])
    labels = sorted(CLASSES[s.label] for s in samples)
    assert labels == ["deitado", "ruminacao"]  # lying+stand descartado, duplicata unida


def test_split_has_no_leakage_and_keeps_blocks():
    ids = list(range(1, 201))
    split = split_by_video_blocks(ids, block_size=10, fractions=(0.7, 0.15, 0.15), seed=0)
    assert set(split) == set(ids)
    counts = {s: sum(v == s for v in split.values()) for s in ("train", "val", "test")}
    assert counts == {"train": 140, "val": 30, "test": 30}
    for start in range(1, 201, 10):  # cada bloco contíguo inteiro num split só
        assert len({split[i] for i in range(start, start + 10)}) == 1
    assert split == split_by_video_blocks(ids, 10, (0.7, 0.15, 0.15), seed=0)


def test_samples_csv_roundtrip(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text(AVA)
    samples = load_samples([p])
    out = tmp_path / "prep" / "samples.csv"
    write_samples_csv(out, samples, {618: "train"})
    rows = read_samples_csv(out)
    assert [r["label"] for r in rows] == [s.label for s in samples]
    assert rows[0]["video_id"] == 618 and rows[0]["split"] == "train"
