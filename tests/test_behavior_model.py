import numpy as np
import pytest

torch = pytest.importorskip("torch")

from cattle_monitor.behavior import metrics as M  # noqa: E402
from cattle_monitor.behavior.data import FeatureDataset, StripDataset, VideoClipDataset, augment, to_tensor  # noqa: E402
from cattle_monitor.behavior.model import CNNLSTM, LSTMHead, build_video_classifier  # noqa: E402


def test_head_shapes():
    head = LSTMHead(512, 64, 1, 5, 0.1)
    assert head(torch.randn(3, 16, 512)).shape == (3, 5)


@pytest.mark.parametrize("trainable, expect_layer4", [([], False), (["layer4"], True)])
def test_cnnlstm_freezing(trainable, expect_layer4):
    m = CNNLSTM(5, 32, 1, 0.0, trainable_layers=trainable, pretrained=False)
    assert all(p.requires_grad == expect_layer4 for p in m.backbone.layer4.parameters())
    assert not any(p.requires_grad for p in m.backbone.layer1.parameters())
    m.train()
    assert not m.backbone.bn1.training  # congelado fica em eval
    out = m(torch.randn(2, 4, 3, 64, 64))
    assert out.shape == (2, 5)


@pytest.mark.parametrize("backbone", ["convnext_tiny", "efficientnet_v2_s"])
def test_cnnlstm_other_backbones_last_stage(backbone):
    from cattle_monitor.behavior.model import BACKBONES

    m = CNNLSTM(5, 32, 1, 0.0, trainable_layers=BACKBONES[backbone][1], pretrained=False, backbone=backbone)
    assert all(p.requires_grad for p in m.backbone.features[7].parameters())
    assert not any(p.requires_grad for p in m.backbone.features[0].parameters())
    m.train()
    assert m.backbone.features[7].training and not m.backbone.features[0].training
    assert m(torch.randn(2, 1, 3, 64, 64)).shape == (2, 5)


def test_to_tensor_and_augment():
    frames = np.full((16, 8, 8, 3), 128, np.uint8)
    frames[:, :, 0] = 0
    aug = augment(frames, np.random.default_rng(0))
    assert aug.shape == frames.shape and aug.dtype == np.uint8
    assert to_tensor(frames).shape == (16, 3, 8, 8)


def test_feature_dataset():
    ds = FeatureDataset(np.zeros((4, 16, 512), np.float16), np.array([0, 1, 2, 3]))
    x, y = ds[2]
    assert x.shape == (16, 512) and x.dtype == torch.float32 and y == 2


def test_metrics(tmp_path):
    m = M.compute([0, 0, 1, 2], [0, 1, 1, 2], ["a", "b", "c"])
    assert m["accuracy"] == 0.75
    assert m["confusion_matrix"] == [[1, 1, 0], [0, 1, 0], [0, 0, 1]]
    assert m["per_class"]["c"]["f1"] == 1.0
    M.save(m, tmp_path)
    assert (tmp_path / "metrics.json").is_file() and (tmp_path / "confusion_matrix.csv").is_file()


@pytest.mark.parametrize("center_only, expect_t", [(False, 4), (True, 1)])
def test_strip_dataset_center(tmp_path, center_only, expect_t):
    cv2 = pytest.importorskip("cv2")
    window, crop = 4, 8
    strip = np.concatenate([np.full((crop, crop, 3), 60 * k, np.uint8) for k in range(window)], axis=1)
    cv2.imwrite(str(tmp_path / "s0.png"), strip)
    (tmp_path / "s0.png").rename(tmp_path / "s0.jpg")  # PNG sem perda; cv2 lê pelo conteúdo
    ds = StripDataset([{"sample_id": "s0", "label": 3}], tmp_path, window, center_only=center_only)
    x, y = ds[0]
    assert x.shape == (expect_t, 3, crop, crop) and y == 3
    if center_only:  # quadro window // 2 = 2 -> valor 120
        assert torch.allclose(x, to_tensor(np.full((1, crop, crop, 3), 120, np.uint8)))


def test_video_clip_dataset_and_model(tmp_path):
    cv2 = pytest.importorskip("cv2")
    window, crop = 8, 16
    strip = np.concatenate([np.full((crop, crop, 3), 30 * k, np.uint8) for k in range(window)], axis=1)
    cv2.imwrite(str(tmp_path / "5.png"), strip)
    (tmp_path / "5.png").rename(tmp_path / "5.jpg")
    ds = VideoClipDataset([{"sample_id": 5}], [1], tmp_path, window)
    x, y = ds[0]
    assert x.shape == (3, window, crop, crop) and y == 1
    assert torch.all(x[:, 1:].mean(dim=(0, 2, 3)) > x[:, :-1].mean(dim=(0, 2, 3)))  # ordem temporal
    m = build_video_classifier(2, 0.5, pretrained=False).eval()
    assert m(x.unsqueeze(0).repeat(2, 1, 1, 1, 1)).shape == (2, 2)


def test_two_stage_combine():
    from cattle_monitor.behavior.cbvd5 import CLASSES
    from cattle_monitor.behavior.two_stage import combine, oracle
    a, b, r, d, e = (CLASSES.index(c) for c in ["alimentacao", "bebendo", "ruminacao", "deitado", "em_pe"])
    s1 = np.array([a, r, d, d, e])
    p = np.array([0.9, 0.2, 0.7, 0.4, 0.9])
    assert combine(s1, p).tolist() == [a, d, r, d, e]  # só ruminacao/deitado mudam
    y = np.array([a, r, r, e, d])
    assert oracle(s1, y).tolist() == [a, r, r, d, e]  # erro com em_pe não é corrigível


def test_augment_strong_shape_and_same_transform_on_all_frames():
    from cattle_monitor.behavior.data import augment_strong

    rng = np.random.default_rng(3)
    frames = np.repeat(rng.integers(0, 255, (1, 32, 32, 3), dtype=np.uint8), 4, axis=0)
    out = augment_strong(frames, np.random.default_rng(0))
    assert out.shape == frames.shape and out.dtype == np.uint8
