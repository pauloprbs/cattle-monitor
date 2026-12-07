"""Bootstrap por grupo (vídeo): as amostras do mesmo vídeo são correlacionadas, então o
intervalo de confiança reamostra vídeos inteiros, não amostras."""

from __future__ import annotations

from typing import Callable

import numpy as np


def bootstrap_by_group(groups, stat: Callable[[np.ndarray], float], n: int = 2000,
                       seed: int = 0) -> np.ndarray:
    """groups: id do grupo por amostra. stat recebe os índices das amostras reamostradas
    (vídeos sorteados com reposição, repetidos se sorteados mais de uma vez) e devolve um
    número. Retorna as n réplicas."""
    groups = np.asarray(groups)
    uniq = np.unique(groups)
    members = [np.flatnonzero(groups == g) for g in uniq]
    rng = np.random.default_rng(seed)
    out = np.empty(n)
    for b in range(n):
        pick = rng.integers(0, len(uniq), len(uniq))
        out[b] = stat(np.concatenate([members[i] for i in pick]))
    return out


def ci(reps: np.ndarray, level: float = 0.95) -> tuple[float, float]:
    a = (1 - level) / 2
    return float(np.quantile(reps, a)), float(np.quantile(reps, 1 - a))
