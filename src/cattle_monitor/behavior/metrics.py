"""Métricas: acurácia, F1 por classe, macro-F1 e matriz de confusão."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support


def compute(y_true, y_pred, classes: list[str]) -> dict:
    labels = list(range(len(classes)))
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "per_class": {
            c: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
            for i, c in enumerate(classes)
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        "classes": classes,
    }


def save(metrics: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    classes = metrics["classes"]
    with (out_dir / "confusion_matrix.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["real \\ previsto", *classes])
        for c, row in zip(classes, metrics["confusion_matrix"]):
            w.writerow([c, *row])


def markdown_table(metrics: dict) -> str:
    lines = ["| classe | precisão | recall | F1 | suporte |", "|---|---|---|---|---|"]
    for c, m in metrics["per_class"].items():
        lines.append(f"| {c} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | {m['support']} |")
    lines.append(f"\nAcurácia {metrics['accuracy']:.3f} · macro-F1 {metrics['macro_f1']:.3f}")
    return "\n".join(lines)


def confusion_markdown(metrics: dict) -> str:
    classes = metrics["classes"]
    cm = np.array(metrics["confusion_matrix"])
    lines = ["| real \\ previsto | " + " | ".join(classes) + " |", "|---" * (len(classes) + 1) + "|"]
    for c, row in zip(classes, cm):
        lines.append(f"| {c} | " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)
