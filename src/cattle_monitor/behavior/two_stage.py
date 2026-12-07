"""Combinação das duas etapas: a etapa 1 (5 classes) decide; quando ela diz ruminacao ou
deitado, a etapa 2 (especialista em mastigação) decide entre as duas."""

from __future__ import annotations

import numpy as np

from .cbvd5 import CLASSES

RUM, LYING = CLASSES.index("ruminacao"), CLASSES.index("deitado")


def combine(stage1_pred, p_rum, threshold: float = 0.5) -> np.ndarray:
    """stage1_pred: índices em CLASSES; p_rum: probabilidade de ruminacao da etapa 2
    (mesma ordem). Retorna as predições finais."""
    pred = np.asarray(stage1_pred).copy()
    routed = np.isin(pred, [RUM, LYING])
    pred[routed] = np.where(np.asarray(p_rum)[routed] >= threshold, RUM, LYING)
    return pred


def tune_threshold(stage1_pred, p_rum, y_true, grid=None) -> tuple[float, float]:
    """Limiar da etapa 2 que maximiza o macro-F1 final (5 classes). Usar só no val.
    Retorna (limiar, macro-F1); em empate fica o limiar mais próximo de 0,5."""
    from . import metrics as M

    grid = np.round(np.arange(0.05, 0.951, 0.05), 2) if grid is None else np.asarray(grid)
    best = (0.5, -1.0)
    for t in sorted(grid, key=lambda t: abs(t - 0.5)):
        f1 = M.compute(y_true, combine(stage1_pred, p_rum, t), CLASSES)["macro_f1"]
        if f1 > best[1] + 1e-12:
            best = (float(t), f1)
    return best


def oracle(stage1_pred, y_true) -> np.ndarray:
    """Teto: etapa 2 perfeita nas amostras encaminhadas que são de fato ruminacao ou deitado."""
    pred, y = np.asarray(stage1_pred).copy(), np.asarray(y_true)
    fixable = np.isin(pred, [RUM, LYING]) & np.isin(y, [RUM, LYING])
    pred[fixable] = y[fixable]
    return pred
