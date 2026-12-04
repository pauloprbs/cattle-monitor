"""Extração dos clipes: para cada caixa anotada, `window` frames em torno do quadro-chave
(de `stride` em `stride` frames), recortados num quadrado em volta da caixa e
redimensionados para crop x crop.

Cada clipe é salvo como UMA imagem JPEG "tira" (crop x crop*window), para ler o
clipe inteiro com uma decodificação só no treino.

A caixa é fixa ao longo da janela (o CBVD-5 não tem identidade nem caixas entre
quadros-chave), como no protocolo AVA.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def square_crop_box(box_norm, width: int, height: int, margin: float = 0.1) -> tuple[int, int, int, int]:
    """Caixa normalizada -> quadrado em pixels (lado = maior lado * (1+margin)),
    centrado na caixa e deslocado para caber na imagem."""
    x1, y1, x2, y2 = box_norm[0] * width, box_norm[1] * height, box_norm[2] * width, box_norm[3] * height
    side = min(max(x2 - x1, y2 - y1) * (1 + margin), width, height)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    left = int(round(min(max(cx - side / 2, 0), width - side)))
    top = int(round(min(max(cy - side / 2, 0), height - side)))
    s = int(round(side))
    return left, top, left + s, top + s


def window_frame_indices(sec: int, fps: float, window: int, n_frames: int, stride: int = 1) -> list[int]:
    """`window` frames espaçados de `stride`, centrados no quadro-chave (sec*fps) e presos ao
    vídeo. O frame de posição window // 2 é o quadro-chave (salvo nas bordas do vídeo)."""
    center = int(round(sec * fps))
    span = (window - 1) * stride + 1
    start = min(max(center - (window // 2) * stride, 0), max(n_frames - span, 0))
    return [min(start + i * stride, n_frames - 1) for i in range(window)]


def read_frames(video_path: Path, indices: set[int]) -> tuple[dict[int, np.ndarray], float, int]:
    """Lê sequencialmente o vídeo e devolve só os frames pedidos (BGR)."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise OSError(f"não abriu o vídeo: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames, last = {}, max(indices) if indices else -1
    i = 0
    while i <= last:
        ok, frame = cap.read()
        if not ok:
            break
        if i in indices:
            frames[i] = frame
        i += 1
    cap.release()
    return frames, fps, n


def extract_video_clips(video_path: Path, samples: list[dict], out_dir: Path, window: int, crop: int,
                        jpeg_quality: int = 90, stride: int = 1) -> int:
    """Extrai as tiras de todas as amostras de um vídeo. Pula as que já existem.
    `samples`: dicts com sample_id, sec, x1..y2. Retorna quantas foram escritas."""
    todo = [s for s in samples if not (out_dir / f"{s['sample_id']}.jpg").exists()]
    if not todo:
        return 0
    cap = cv2.VideoCapture(str(video_path))
    fps, n = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    plans = {s["sample_id"]: window_frame_indices(s["sec"], fps, window, n, stride) for s in todo}
    frames, _, _ = read_frames(video_path, {i for idx in plans.values() for i in idx})
    if not frames:
        raise OSError(f"nenhum frame lido de {video_path}")

    available = sorted(frames)

    def nearest(i: int) -> np.ndarray:
        # Vídeo mais curto que o metadado: usa o frame lido mais próximo.
        return frames[i] if i in frames else frames[min(available, key=lambda k: abs(k - i))]

    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for s in todo:
        tiles = []
        for i in plans[s["sample_id"]]:
            frame = nearest(i)
            h, w = frame.shape[:2]
            l, t, r, b = square_crop_box((s["x1"], s["y1"], s["x2"], s["y2"]), w, h)
            tiles.append(cv2.resize(frame[t:b, l:r], (crop, crop), interpolation=cv2.INTER_AREA))
        strip = np.concatenate(tiles, axis=1)
        cv2.imwrite(str(out_dir / f"{s['sample_id']}.jpg"), strip, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
        written += 1
    return written


def load_strip(path: Path, window: int) -> np.ndarray:
    """Tira JPEG -> array (window, crop, crop, 3) RGB uint8."""
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise OSError(f"não leu {path}")
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    return img.reshape(h, window, w // window, 3).transpose(1, 0, 2, 3)
