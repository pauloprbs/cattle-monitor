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


def oracle(stage1_pred, y_true) -> np.ndarray:
    """Teto: etapa 2 perfeita nas amostras encaminhadas que são de fato ruminacao ou deitado."""
    pred, y = np.asarray(stage1_pred).copy(), np.asarray(y_true)
    fixable = np.isin(pred, [RUM, LYING]) & np.isin(y, [RUM, LYING])
    pred[fixable] = y[fixable]
    return pred
