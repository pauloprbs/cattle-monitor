"""E11: correção de desvio de prior sem rótulos (EM de Saerens, Latinne e Decaestecker, 2002).

Se a proporção das classes no conjunto avaliado difere da do treino, as probabilidades do
modelo ficam presas ao prior de treino. O EM estima o novo prior só com as probabilidades
preditas (sem rótulos) e reponderá cada amostra: p'(c|x) ∝ p(c|x) · π_novo(c) / π_treino(c).
"""

from __future__ import annotations

import numpy as np


def effective_train_prior(counts, weighting: str | None) -> np.ndarray:
    """Prior que o modelo "vê" no treino: frequência × peso da perda por classe
    (inverse_sqrt: peso 1/√n -> prior efetivo ∝ √n)."""
    n = np.asarray(counts, dtype=float)
    if weighting == "inverse_sqrt":
        p = np.sqrt(n)
    elif weighting == "inverse":
        p = np.ones_like(n)
    else:
        p = n
    return p / p.sum()


def reweight(probs: np.ndarray, train_prior, new_prior) -> np.ndarray:
    p = np.asarray(probs, dtype=float) * (np.asarray(new_prior) / np.asarray(train_prior))
    return p / p.sum(axis=1, keepdims=True)


def em_prior(probs: np.ndarray, train_prior, iters: int = 100, tol: float = 1e-6) -> tuple[np.ndarray, np.ndarray]:
    """Retorna (probabilidades ajustadas, prior estimado)."""
    probs = np.asarray(probs, dtype=float)
    train_prior = np.asarray(train_prior, dtype=float)
    prior = train_prior.copy()
    adj = probs
    for _ in range(iters):
        adj = reweight(probs, train_prior, prior)
        new = adj.mean(axis=0)
        if np.abs(new - prior).max() < tol:
            prior = new
            break
        prior = new
    return reweight(probs, train_prior, prior), prior
