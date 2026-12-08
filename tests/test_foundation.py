from types import SimpleNamespace

import pytest

torch = pytest.importorskip("torch")

from cattle_monitor.behavior.foundation import FOUNDATION, embed  # noqa: E402


class FakeModel:
    def __init__(self, dim):
        self.dim = dim

    def __call__(self, pixel_values):
        b = pixel_values.shape[0]
        tokens = torch.arange(b * 5 * self.dim, dtype=torch.float32).view(b, 5, self.dim)
        return SimpleNamespace(last_hidden_state=tokens, pooler_output=tokens[:, 0])


@pytest.mark.parametrize("name", list(FOUNDATION))
def test_embed_dimension_matches_registry(name):
    dim = 768
    f = embed(name, FakeModel(dim), torch.zeros(2, 3, 224, 224))
    assert f.shape == (2, FOUNDATION[name][3])


def test_dinov2_embed_is_cls_plus_patch_mean():
    m = FakeModel(4)
    f = embed("dinov2_b", m, torch.zeros(1, 3, 8, 8))
    tok = m(torch.zeros(1, 3, 8, 8)).last_hidden_state
    assert torch.equal(f[0, :4], tok[0, 0]) and torch.allclose(f[0, 4:], tok[0, 1:].mean(0))
