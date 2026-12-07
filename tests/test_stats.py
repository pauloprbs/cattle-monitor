import numpy as np

from cattle_monitor.behavior.stats import bootstrap_by_group, ci


def test_bootstrap_resamples_whole_groups():
    groups = np.array([0, 0, 1, 1, 1])
    seen = set()
    reps = bootstrap_by_group(groups, lambda idx: seen.add(tuple(sorted(idx))) or len(idx), n=200)
    # cada réplica tem 2 grupos inteiros: 4 (0+0), 5 (0+1) ou 6 (1+1) amostras
    assert set(reps) <= {4.0, 5.0, 6.0}
    assert all(set(s) in ({0, 1}, {2, 3, 4}, {0, 1, 2, 3, 4}) for s in seen)


def test_ci_contains_true_mean():
    rng = np.random.default_rng(0)
    x = rng.normal(1.0, 0.1, 500)
    groups = np.arange(500)
    lo, hi = ci(bootstrap_by_group(groups, lambda idx: x[idx].mean(), n=500))
    assert lo < 1.0 < hi and hi - lo < 0.05
