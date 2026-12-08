"""Métricas de tracking: CLEAR-MOT e IDF1 (motmetrics) e HOTA (Luiten et al. 2021).

Entrada comum: duas listas do mesmo tamanho (uma posição por frame) com arrays
[id, x0, y0, x1, y1]. O HOTA segue o algoritmo de referência do TrackEval
(hota.py): alinhamento global por par de IDs, Hungarian por frame, média em
alfa = 0,05..0,95.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

ALPHAS = np.arange(0.05, 0.96, 0.05)


def iou_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU entre caixas xyxy: a (n, 4), b (m, 4) -> (n, m)."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    x0 = np.maximum(a[:, None, 0], b[None, :, 0])
    y0 = np.maximum(a[:, None, 1], b[None, :, 1])
    x1 = np.minimum(a[:, None, 2], b[None, :, 2])
    y1 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x1 - x0, 0, None) * np.clip(y1 - y0, 0, None)
    area_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter
    return np.where(union > 0, inter / np.maximum(union, 1e-12), 0.0)


def clear_mot(gt: list[np.ndarray], tr: list[np.ndarray], iou_thr: float = 0.5) -> dict:
    """MOTA, IDF1, trocas de ID etc. via motmetrics, casando com IoU >= iou_thr."""
    import motmetrics as mm

    acc = mm.MOTAccumulator(auto_id=True)
    for g, t in zip(gt, tr):
        iou = iou_matrix(g[:, 1:5], t[:, 1:5])
        dist = 1.0 - iou
        dist[iou < iou_thr] = np.nan
        acc.update(g[:, 0].astype(int).tolist(), t[:, 0].astype(int).tolist(), dist)
    mh = mm.metrics.create()
    names = ["num_frames", "mota", "motp", "idf1", "idp", "idr", "recall", "precision",
             "num_switches", "num_fragmentations", "num_false_positives", "num_misses",
             "mostly_tracked", "mostly_lost", "num_unique_objects"]
    s = mh.compute(acc, metrics=names, name="acc")
    out = {k: float(s[k].iloc[0]) for k in names}
    out["motp_iou"] = 1.0 - out.pop("motp")  # motmetrics devolve distância média (1 - IoU)
    return out


def _ids(frames: list[np.ndarray]) -> dict[int, int]:
    uniq = sorted({int(i) for f in frames for i in f[:, 0]})
    return {u: k for k, u in enumerate(uniq)}


def hota(gt: list[np.ndarray], tr: list[np.ndarray]) -> dict:
    """HOTA, DetA, AssA e LocA (média sobre alfa), como no TrackEval."""
    gmap, tmap = _ids(gt), _ids(tr)
    ng, nt = len(gmap), len(tmap)
    sims = []
    pot = np.zeros((ng, nt))
    gcount = np.zeros((ng, 1))
    tcount = np.zeros((1, nt))
    for g, t in zip(gt, tr):
        gi = np.array([gmap[int(i)] for i in g[:, 0]], dtype=int)
        ti = np.array([tmap[int(i)] for i in t[:, 0]], dtype=int)
        s = iou_matrix(g[:, 1:5], t[:, 1:5])
        sims.append((gi, ti, s))
        if len(gi) and len(ti):
            denom = s.sum(0)[None, :] + s.sum(1)[:, None] - s
            pot[np.ix_(gi, ti)] += np.where(denom > 0, s / np.maximum(denom, 1e-12), 0)
        gcount[gi] += 1
        tcount[0, ti] += 1
    align = pot / np.maximum(gcount + tcount - pot, 1e-12)

    na = len(ALPHAS)
    tp, fn, fp = np.zeros(na), np.zeros(na), np.zeros(na)
    loc = np.zeros(na)
    matches = np.zeros((na, ng, nt))
    for gi, ti, s in sims:
        if len(gi) == 0 or len(ti) == 0:
            fn += len(gi)
            fp += len(ti)
            continue
        score = align[np.ix_(gi, ti)] * s
        r, c = linear_sum_assignment(-score)
        for a, alpha in enumerate(ALPHAS):
            ok = s[r, c] >= alpha - np.finfo(float).eps
            rr, cc = r[ok], c[ok]
            n = len(rr)
            tp[a] += n
            fn[a] += len(gi) - n
            fp[a] += len(ti) - n
            loc[a] += s[rr, cc].sum()
            matches[a, gi[rr], ti[cc]] += 1

    ass = np.zeros(na)
    for a in range(na):
        m = matches[a]
        ass_iou = m / np.maximum(gcount + tcount - m, 1e-12)
        ass[a] = (m * ass_iou).sum() / max(1.0, tp[a])
    det = tp / np.maximum(1.0, tp + fn + fp)
    h = np.sqrt(det * ass)
    loca = loc / np.maximum(1e-12, tp)
    return {"hota": float(h.mean()), "deta": float(det.mean()), "assa": float(ass.mean()),
            "loca": float(np.where(tp > 0, loca, 1.0).mean()), "hota_alpha50": float(h[9])}
