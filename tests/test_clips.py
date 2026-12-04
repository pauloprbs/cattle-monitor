import cv2
import numpy as np
import pytest

from cattle_monitor.behavior.clips import extract_video_clips, load_strip, square_crop_box, window_frame_indices


def test_square_crop_inside_image():
    for box in [(0.0, 0.0, 0.1, 0.3), (0.9, 0.8, 1.0, 1.0), (0.4, 0.4, 0.6, 0.5)]:
        l, t, r, b = square_crop_box(box, 1920, 1080)
        assert 0 <= l < r <= 1920 and 0 <= t < b <= 1080
        assert r - l == b - t


def test_window_indices():
    assert window_frame_indices(2, 25.0, 16, 250) == list(range(42, 58))
    assert window_frame_indices(0, 25.0, 16, 250) == list(range(0, 16))  # preso no início
    assert window_frame_indices(10, 25.0, 16, 250) == list(range(234, 250))  # preso no fim


def test_window_indices_stride():
    idx = window_frame_indices(2, 25.0, 32, 250, stride=2)
    assert idx == list(range(18, 82, 2)) and idx[16] == 50  # posição window//2 = quadro-chave
    assert window_frame_indices(0, 25.0, 32, 250, stride=2) == list(range(0, 64, 2))
    assert window_frame_indices(10, 25.0, 32, 250, stride=2) == list(range(187, 250, 2))


@pytest.fixture
def synthetic_video(tmp_path):
    """Vídeo 320x240, 25 fps, 3 s; o canal azul codifica o índice do frame."""
    path = tmp_path / "7.mp4"
    vw = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 25.0, (320, 240))
    if not vw.isOpened():
        pytest.skip("codec mp4v indisponível")
    for i in range(75):
        frame = np.zeros((240, 320, 3), np.uint8)
        frame[..., 0] = i * 3
        vw.write(frame)
    vw.release()
    return path


def test_extract_and_load_strip(synthetic_video, tmp_path):
    samples = [{"sample_id": 0, "sec": 1, "x1": 0.25, "y1": 0.25, "x2": 0.5, "y2": 0.75}]
    out = tmp_path / "clips"
    assert extract_video_clips(synthetic_video, samples, out, window=16, crop=32) == 1
    assert extract_video_clips(synthetic_video, samples, out, window=16, crop=32) == 0  # idempotente
    clip = load_strip(out / "0.jpg", window=16)
    assert clip.shape == (16, 32, 32, 3)
    blue = clip[..., 2].mean(axis=(1, 2))  # RGB: azul é o último canal
    assert np.all(np.diff(blue) > 0)  # frames em ordem temporal
    assert abs(blue[8] - 25 * 3) < 6  # frame central ~ quadro-chave (sec 1 = frame 25)


def test_extract_with_stride(synthetic_video, tmp_path):
    samples = [{"sample_id": 1, "sec": 1, "x1": 0.25, "y1": 0.25, "x2": 0.5, "y2": 0.75}]
    out = tmp_path / "clips_s2"
    assert extract_video_clips(synthetic_video, samples, out, window=8, crop=32, stride=2) == 1
    blue = load_strip(out / "1.jpg", window=8)[..., 2].mean(axis=(1, 2))
    assert np.all(np.diff(blue) > 4)  # passo de 2 frames = +6 no azul
    assert abs(blue[4] - 25 * 3) < 6  # posição window//2 = quadro-chave
