"""Datasets PyTorch: tiras JPEG (baseline B) e features pré-extraídas (baseline A)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from .clips import load_strip

IMAGENET_MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
IMAGENET_STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
# Normalização usada no pré-treino Kinetics-400 dos modelos de vídeo do torchvision.
KINETICS_MEAN = torch.tensor([0.43216, 0.394666, 0.37645]).view(3, 1, 1, 1)
KINETICS_STD = torch.tensor([0.22803, 0.22145, 0.216989]).view(3, 1, 1, 1)


def to_tensor(frames: np.ndarray) -> torch.Tensor:
    """(T, H, W, 3) uint8 RGB -> (T, 3, H, W) float normalizado (ImageNet)."""
    x = torch.from_numpy(frames).permute(0, 3, 1, 2).float().div_(255)
    return (x - IMAGENET_MEAN) / IMAGENET_STD


def augment(frames: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Mesma transformação em todos os frames: flip horizontal + brilho/contraste."""
    if rng.random() < 0.5:
        frames = frames[:, :, ::-1]
    alpha = rng.uniform(0.8, 1.2)  # contraste
    beta = rng.uniform(-20, 20)  # brilho
    return np.clip(frames.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)


def augment_strong(frames: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """E13: contra o atalho de iluminação (dia colorido x noite IR) e o sobreajuste. Mesma
    transformação em todos os frames: recorte aleatório (escala 0,7–1) redimensionado de volta,
    flip, cinza com p=0,3 (o dia passa a parecer IR), gama 0,7–1,5, brilho/contraste, ruído
    gaussiano (o IR é ruidoso) e desfoque leve com p=0,2."""
    import cv2

    t, h, w, _ = frames.shape
    s = rng.uniform(0.7, 1.0)
    ch, cw = int(h * s), int(w * s)
    y0, x0 = rng.integers(0, h - ch + 1), rng.integers(0, w - cw + 1)
    out = np.stack([cv2.resize(f[y0:y0 + ch, x0:x0 + cw], (w, h), interpolation=cv2.INTER_LINEAR) for f in frames])
    if rng.random() < 0.5:
        out = out[:, :, ::-1]
    x = out.astype(np.float32) / 255.0
    if rng.random() < 0.3:
        x = np.repeat(x.mean(axis=3, keepdims=True), 3, axis=3)
    x = np.power(x, rng.uniform(0.7, 1.5))
    x = x * rng.uniform(0.8, 1.2) + rng.uniform(-0.08, 0.08)
    if rng.random() < 0.5:
        x = x + rng.normal(0.0, rng.uniform(0.0, 0.04), x.shape).astype(np.float32)
    x = np.clip(x * 255.0, 0, 255).astype(np.uint8)
    if rng.random() < 0.2:
        x = np.stack([cv2.GaussianBlur(f, (5, 5), rng.uniform(0.5, 1.5)) for f in x])
    return x


class StripDataset(Dataset):
    """Tiras JPEG -> (T, 3, H, W). `center_only=True` devolve só o quadro central
    (o quadro-chave anotado, índice window // 2), com T = 1."""

    def __init__(self, rows: list[dict], clips_dir: Path, window: int, train_aug: bool | str = False,
                 center_only: bool = False) -> None:
        self.rows, self.clips_dir, self.window = rows, Path(clips_dir), window
        self.train_aug, self.center_only = train_aug, center_only

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int) -> tuple[torch.Tensor, int]:
        r = self.rows[i]
        frames = load_strip(self.clips_dir / f"{r['sample_id']}.jpg", self.window)
        if self.center_only:
            frames = frames[self.window // 2:self.window // 2 + 1]
        if self.train_aug:
            # torch.initial_seed() muda por worker e por época -> augmentação não se repete.
            fn = augment_strong if self.train_aug == "strong" else augment
            frames = fn(frames, np.random.default_rng([torch.initial_seed() % 2**32, i]))
        return to_tensor(np.ascontiguousarray(frames)), r["label"]


class VideoClipDataset(Dataset):
    """Tiras JPEG -> (3, T, H, W) normalizado (Kinetics), para modelos de vídeo 3D.
    `labels` vem pronto (ex.: binário ruminando/deitado); -1 = sem rótulo (só inferência)."""

    def __init__(self, rows: list[dict], labels: list[int], clips_dir: Path, window: int,
                 train_aug: bool = False) -> None:
        assert len(rows) == len(labels)
        self.rows, self.labels, self.clips_dir, self.window = rows, list(labels), Path(clips_dir), window
        self.train_aug = train_aug

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int) -> tuple[torch.Tensor, int]:
        frames = load_strip(self.clips_dir / f"{self.rows[i]['sample_id']}.jpg", self.window)
        if self.train_aug:
            frames = augment(frames, np.random.default_rng([torch.initial_seed() % 2**32, i]))
        x = torch.from_numpy(np.ascontiguousarray(frames)).permute(3, 0, 1, 2).float().div_(255)
        return (x - KINETICS_MEAN) / KINETICS_STD, self.labels[i]


class FeatureDataset(Dataset):
    """Features (N, T, 512) já em memória."""

    def __init__(self, feats: np.ndarray, labels: np.ndarray) -> None:
        self.feats = torch.from_numpy(np.asarray(feats, dtype=np.float32))
        self.labels = torch.from_numpy(np.asarray(labels, dtype=np.int64))

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, i: int) -> tuple[torch.Tensor, int]:
        return self.feats[i], int(self.labels[i])
