import numpy as np

from cattle_monitor.behavior.prior_shift import effective_train_prior, em_prior, reweight


def test_effective_prior():
    np.testing.assert_allclose(effective_train_prior([1, 4], None), [0.2, 0.8])
    np.testing.assert_allclose(effective_train_prior([1, 4], "inverse_sqrt"), [1 / 3, 2 / 3])


def test_reweight_identity_when_priors_equal():
    p = np.array([[0.7, 0.3], [0.2, 0.8]])
    np.testing.assert_allclose(reweight(p, [0.5, 0.5], [0.5, 0.5]), p)


def test_em_recovers_shifted_prior():
    # x ~ N(±1, 1); posterior exato sob prior de treino 50/50; no novo conjunto 80% é classe 1.
    rng = np.random.default_rng(0)
    y = (rng.random(5000) < 0.8).astype(int)
    x = rng.normal(np.where(y == 1, 1.0, -1.0), 1.0)
    lik = np.stack([np.exp(-(x + 1) ** 2 / 2), np.exp(-(x - 1) ** 2 / 2)], 1)
    post = lik / lik.sum(1, keepdims=True)
    _, prior = em_prior(post, [0.5, 0.5])
    assert abs(prior[1] - 0.8) < 0.05
