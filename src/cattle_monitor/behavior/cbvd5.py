"""Anotações do CBVD-5 (formato AVA) -> amostras de classe única + divisão por vídeo.

Formato AVA (uma linha por rótulo; a mesma caixa repete com outro action_id):
    video_id, segundo, x1, y1, x2, y2 (normalizados 0-1), action_id, person_id
Ações: 1 stand, 2 lying down, 3 foraging, 4 drinking water, 5 rumination.

Decisões (combinadas com o autor do TCC em 02/Dez/2026):
- 5 classes únicas, prioridade atividade > postura:
  foraging -> alimentacao, drinking -> bebendo, rumination -> ruminacao,
  senão lying -> deitado, stand -> em_pe. lying+stand sem atividade é descartado.
- ava_test é cópia do ava_val e há vídeos em train e val ao mesmo tempo, então a
  divisão oficial é ignorada: junta train+val e redivide por blocos de IDs contíguos.
"""

from __future__ import annotations

import csv
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

CLASSES = ["alimentacao", "bebendo", "ruminacao", "deitado", "em_pe"]
STAND, LYING, FORAGING, DRINKING, RUMINATION = 1, 2, 3, 4, 5


@dataclass(frozen=True)
class Sample:
    video_id: int
    sec: int
    box: tuple[float, float, float, float]  # x1, y1, x2, y2 normalizados
    label: int  # índice em CLASSES


def map_label(actions: set[int]) -> int | None:
    """Rótulos AVA de uma caixa -> índice em CLASSES (None = descartar)."""
    if FORAGING in actions:
        return CLASSES.index("alimentacao")
    if DRINKING in actions:
        return CLASSES.index("bebendo")
    if RUMINATION in actions:
        return CLASSES.index("ruminacao")
    if actions == {LYING}:
        return CLASSES.index("deitado")
    if actions == {STAND}:
        return CLASSES.index("em_pe")
    return None


def load_samples(csv_paths: list[Path]) -> list[Sample]:
    """Lê um ou mais CSVs AVA, agrupa rótulos por caixa e mapeia para classe única."""
    actions: dict[tuple, set[int]] = defaultdict(set)
    for path in csv_paths:
        with Path(path).open(newline="") as fh:
            for row in csv.reader(fh):
                if not row:
                    continue
                vid, sec, x1, y1, x2, y2, act = row[:7]
                box = tuple(round(float(v), 4) for v in (x1, y1, x2, y2))
                actions[(int(vid), int(sec), box)].add(int(act))
    samples = []
    for (vid, sec, box), acts in sorted(actions.items()):
        label = map_label(acts)
        if label is not None:
            samples.append(Sample(vid, sec, box, label))
    return samples


def split_by_video_blocks(video_ids: list[int], block_size: int, fractions: tuple[float, float, float],
                          seed: int) -> dict[int, str]:
    """Agrupa IDs ordenados em blocos contíguos e sorteia blocos para train/val/test.

    Blocos contíguos porque vídeos com IDs vizinhos tendem a ser trechos seguidos
    da mesma câmera; separá-los ao acaso vazaria cena entre treino e teste.
    """
    ids = sorted(set(video_ids))
    blocks = [ids[i:i + block_size] for i in range(0, len(ids), block_size)]
    random.Random(seed).shuffle(blocks)
    n_train = round(fractions[0] * len(blocks))
    n_val = round(fractions[1] * len(blocks))
    assignment = {}
    for i, block in enumerate(blocks):
        split = "train" if i < n_train else "val" if i < n_train + n_val else "test"
        for vid in block:
            assignment[vid] = split
    return assignment


def cv_split_by_video_blocks(video_ids: list[int], block_size: int, k: int, fold: int,
                             val_fraction: float, seed: int) -> dict[int, str]:
    """Validação cruzada por blocos contíguos de vídeos (mesma razão de split_by_video_blocks).

    Os blocos são sorteados e distribuídos em k partições; a partição `fold` é o test. Dos
    blocos restantes, `val_fraction` do total de blocos vai para o val (sorteio que depende
    do fold) e o resto para o train. Cada vídeo aparece no test em exatamente um fold.
    """
    if not 0 <= fold < k:
        raise ValueError(f"fold deve estar em [0, {k})")
    ids = sorted(set(video_ids))
    blocks = [ids[i:i + block_size] for i in range(0, len(ids), block_size)]
    random.Random(seed).shuffle(blocks)
    test = [b for i, b in enumerate(blocks) if i % k == fold]
    rest = [b for i, b in enumerate(blocks) if i % k != fold]
    random.Random(seed * 1000 + fold).shuffle(rest)
    n_val = round(val_fraction * len(blocks))
    assignment = {}
    for split, group in (("test", test), ("val", rest[:n_val]), ("train", rest[n_val:])):
        for block in group:
            for vid in block:
                assignment[vid] = split
    return assignment


def apply_cv_split(rows: list[dict], block_size: int, k: int, fold: int, val_fraction: float,
                   seed: int) -> list[dict]:
    """Cópia de rows (de read_samples_csv) com a coluna split trocada pela do fold."""
    split_of = cv_split_by_video_blocks([r["video_id"] for r in rows], block_size, k, fold, val_fraction, seed)
    return [{**r, "split": split_of[r["video_id"]]} for r in rows]


def write_samples_csv(path: Path, samples: list[Sample], split_of: dict[int, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["sample_id", "video_id", "sec", "x1", "y1", "x2", "y2", "label", "class", "split"])
        for i, s in enumerate(samples):
            w.writerow([i, s.video_id, s.sec, *s.box, s.label, CLASSES[s.label], split_of[s.video_id]])


def read_samples_csv(path: Path) -> list[dict]:
    with Path(path).open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["sample_id"], r["video_id"], r["sec"], r["label"] = (
            int(r["sample_id"]), int(r["video_id"]), int(r["sec"]), int(r["label"]))
        for k in ("x1", "y1", "x2", "y2"):
            r[k] = float(r[k])
    return rows
