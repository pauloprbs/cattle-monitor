"""E10: a mastigação aparece nos clipes? Diagnóstico com features de movimento feitas à mão.

    python scripts/diag_motion.py [--crop 112] [--num-workers 4]

Para cada clipe longo (32 frames, passo 2 = 12,5 quadros/s, 2,5 s) de ruminacao ou deitado:
o recorte em tons de cinza é dividido numa grade 4x4; por célula, mede-se a energia da
diferença entre frames e a fração da potência espectral nas faixas 0,5-1,0, 1,0-1,6 e
1,6-2,5 Hz (mastigação bovina ~1 Hz). Como a cabeça pode estar em qualquer célula, as
células também entram ordenadas por energia. Regressão logística (classes balanceadas)
treinada no train; reporta macro-F1 e AUC no val e no test.
Se ficar perto do acaso (AUC ~0,5), o movimento da mandíbula não é visível nessa resolução.
Saída: results/E10_motion.md e results/E10_motion_features.npz (cache)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, Dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.behavior.cbvd5 import read_samples_csv  # noqa: E402
from cattle_monitor.behavior.clips import load_strip  # noqa: E402
from cattle_monitor.behavior.config import load_config  # noqa: E402

CLASSES = ["deitado", "ruminacao"]
BANDS = [(0.5, 1.0), (1.0, 1.6), (1.6, 2.5)]


def motion_features(frames: np.ndarray, fps: float, grid: int = 4) -> np.ndarray:
    """frames (T, H, W, 3) uint8 -> vetor de features de movimento."""
    g = frames.astype(np.float32).mean(axis=3)  # (T, H, W)
    t, h, w = g.shape
    ch, cw = h // grid, w // grid
    cells = g[:, :ch * grid, :cw * grid].reshape(t, grid, ch, grid, cw).transpose(1, 3, 0, 2, 4)
    cells = cells.reshape(grid * grid, t, ch * cw)  # (C, T, pixels)
    diff = np.abs(np.diff(cells, axis=1)).mean(axis=2)  # (C, T-1)
    energy = diff.mean(axis=1)  # (C,)
    burst = diff.std(axis=1)
    # Espectro da série de diferenças por célula (a mastigação aparece como periodicidade).
    series = diff - diff.mean(axis=1, keepdims=True)
    power = np.abs(np.fft.rfft(series, axis=1)) ** 2
    freqs = np.fft.rfftfreq(series.shape[1], d=1 / fps)
    total = power[:, 1:].sum(axis=1) + 1e-9
    bands = np.stack([power[:, (freqs >= lo) & (freqs < hi)].sum(axis=1) / total for lo, hi in BANDS], 1)
    per_cell = np.concatenate([energy[:, None], burst[:, None], bands], axis=1)  # (C, 5)
    order = np.argsort(-energy)
    glob = [energy.mean(), energy.max(), np.abs(np.diff(g, axis=0)).mean()]
    return np.concatenate([per_cell.ravel(), per_cell[order[:4]].ravel(), glob]).astype(np.float32)


class Feats(Dataset):
    def __init__(self, rows, clips_dir: Path, window: int, fps: float):
        self.rows, self.clips_dir, self.window, self.fps = rows, clips_dir, window, fps

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        frames = load_strip(self.clips_dir / f"{self.rows[i]['sample_id']}.jpg", self.window)
        return torch.from_numpy(motion_features(frames, self.fps))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/cbvd5.yaml")
    ap.add_argument("--crop", type=int, default=112)
    ap.add_argument("--window", type=int, help="padr?o: chew.window do config")
    ap.add_argument("--stride", type=int, help="padr?o: chew.stride do config; 1 = clipes clips_w<N>_c<crop>")
    ap.add_argument("--num-workers", type=int, default=4)
    args = ap.parse_args()
    cfg = load_config(args.config)
    cc, prep = cfg["chew"], cfg["data"]["prep_dir"]
    window, stride = args.window or cc["window"], args.stride or cc["stride"]
    clips_dir = prep / (f"clips_w{window}_s{stride}_c{args.crop}" if stride > 1 else f"clips_w{window}_c{args.crop}")
    fps = 25.0 / stride
    rows = [r for r in read_samples_csv(prep / "samples.csv") if r["class"] in CLASSES]

    cache = cfg["results_dir"] / f"E10_motion_features_{clips_dir.name}.npz"
    if cache.is_file():
        X = np.load(cache)["X"]
    else:
        dl = DataLoader(Feats(rows, clips_dir, window, fps), batch_size=64, num_workers=args.num_workers)
        X = torch.cat(list(dl)).numpy()
        np.savez_compressed(cache, X=X)
    y = np.array([CLASSES.index(r["class"]) for r in rows])
    split = np.array([r["split"] for r in rows])

    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", C=0.1))
    clf.fit(X[split == "train"], y[split == "train"])
    lines = [f"# E10: diagnóstico de movimento (ruminacao x deitado, clipes {clips_dir.name})", "",
             f"{X.shape[1]} features por clipe; regressão logística balanceada treinada no train.", "",
             "| split | n | macro-F1 | AUC | macro-F1 de chutar a classe majoritária |", "|---|---|---|---|---|"]
    for s in ("train", "val", "test"):
        m = split == s
        p = clf.predict_proba(X[m])[:, 1]
        maj = f1_score(y[m], np.full(m.sum(), np.bincount(y[split == "train"]).argmax()), average="macro")
        lines.append(f"| {s} | {m.sum()} | {f1_score(y[m], p >= 0.5, average='macro'):.3f} | "
                     f"{roc_auc_score(y[m], p):.3f} | {maj:.3f} |".replace(".", ","))
    # Quanto a energia sozinha separa (ruminação mexe mais?).
    e = X[:, -3]
    lines += ["", "Energia média de movimento (média das células), mediana por classe e split:", "",
              "| split | deitado | ruminacao | AUC só da energia |", "|---|---|---|---|"]
    for s in ("train", "val", "test"):
        m = split == s
        lines.append(f"| {s} | {np.median(e[m & (y == 0)]):.2f} | {np.median(e[m & (y == 1)]):.2f} | "
                     f"{roc_auc_score(y[m], e[m]):.3f} |".replace(".", ","))
    out = cfg["results_dir"] / f"E10_motion_{clips_dir.name}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
