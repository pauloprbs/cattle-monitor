"""Funções de treino comuns aos scripts train_behavior.py e train_chew.py."""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import torch


def seed_all(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def class_weights(labels, n: int, mode: str) -> torch.Tensor | None:
    """Peso por classe para a perda: 1/sqrt(frequência), normalizado para média 1."""
    if mode == "none":
        return None
    counts = np.bincount(np.asarray(labels), minlength=n).astype(np.float64)
    w = 1.0 / np.sqrt(np.maximum(counts, 1))
    return torch.tensor(w / w.mean(), dtype=torch.float32)


def run_epoch(model, dl, device, use_bf16, loss_fn=None, opt=None):
    """Uma passada no DataLoader. Com `opt`, treina. Retorna (perda média, y_true, y_pred)."""
    train = opt is not None
    model.train(train)
    preds, trues, total_loss = [], [], 0.0
    with torch.set_grad_enabled(train):
        for x, y in dl:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            with torch.autocast(device.type, dtype=torch.bfloat16, enabled=use_bf16):
                logits = model(x)
            loss = loss_fn(logits.float(), y)
            if train:
                opt.zero_grad(set_to_none=True)
                loss.backward()
                opt.step()
            total_loss += loss.item() * len(y)
            preds.append(logits.argmax(1).cpu())
            trues.append(y.cpu())
    y_true, y_pred = torch.cat(trues).numpy(), torch.cat(preds).numpy()
    return total_loss / len(y_true), y_true, y_pred


@torch.no_grad()
def predict_proba(model, dl, device, use_bf16) -> np.ndarray:
    """Probabilidades (N, C) na ordem do DataLoader (sem shuffle)."""
    model.eval()
    out = []
    for x, _ in dl:
        with torch.autocast(device.type, dtype=torch.bfloat16, enabled=use_bf16):
            logits = model(x.to(device, non_blocking=True))
        out.append(torch.softmax(logits.float(), 1).cpu())
    return torch.cat(out).numpy()


def plain(obj):
    """Path -> str (recursivo) para salvar o config em YAML."""
    if isinstance(obj, dict):
        return {k: plain(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [plain(v) for v in obj]
    return str(obj) if isinstance(obj, Path) else obj
