import pytest

from cattle_monitor.behavior.cbvd5 import apply_cv_split, cv_split_by_video_blocks

IDS = list(range(1, 501))  # 50 blocos de 10


def test_each_video_in_test_exactly_once_and_blocks_kept():
    seen = {}
    for fold in range(5):
        split = cv_split_by_video_blocks(IDS, 10, 5, fold, 0.15, seed=42)
        assert set(split) == set(IDS)
        for v, s in split.items():
            if s == "test":
                assert v not in seen
                seen[v] = fold
        # blocos contíguos inteiros no mesmo split
        for b in range(0, 500, 10):
            assert len({split[v] for v in IDS[b:b + 10]}) == 1
        counts = {s: sum(x == s for x in split.values()) for s in ("train", "val", "test")}
        assert counts == {"test": 100, "val": 80, "train": 320}
    assert set(seen) == set(IDS)


def test_invalid_fold():
    with pytest.raises(ValueError):
        cv_split_by_video_blocks(IDS, 10, 5, 5, 0.15, seed=0)


def test_apply_cv_split_does_not_mutate():
    rows = [{"video_id": v, "split": "train"} for v in IDS]
    out = apply_cv_split(rows, 10, 5, 0, 0.15, seed=1)
    assert all(r["split"] == "train" for r in rows)
    assert {r["split"] for r in out} == {"train", "val", "test"}
