"""Paired block bootstrap: same RNG as the reference implementation, pairing, shapes and statistics."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import simulation as SIM


def reference_indices(n_obs, n_sim, n_months, block, seed):
    """Index generation exactly as in the reference implementation (global legacy RNG)."""
    np.random.seed(seed)
    out = []
    for _ in range(n_sim):
        starts = np.random.randint(0, n_obs - block + 1, n_months // block)
        out.append(np.concatenate([np.arange(s, s + block) for s in starts]))
    return np.array(out)


def test_indices_identical_to_reference():
    np.testing.assert_array_equal(SIM.block_indices(237, 500, 120, 12, 2270),
                                  reference_indices(237, 500, 120, 12, 2270))


def test_fixed_seed_reproducible_and_seed_matters():
    a, b = SIM.block_indices(237, 50), SIM.block_indices(237, 50)
    np.testing.assert_array_equal(a, b)
    assert not np.array_equal(a, SIM.block_indices(237, 50, seed=1))


def test_blocks_are_consecutive_and_in_range():
    idx = SIM.block_indices(237, 200, 120, 12)
    assert idx.shape == (200, 120) and idx.min() >= 0 and idx.max() <= 236
    blocks = idx.reshape(200, 10, 12)
    assert (np.diff(blocks, axis=2) == 1).all()


def _returns(n=60):
    rng = np.random.default_rng(3)
    return pd.DataFrame({C.STRATEGY: rng.normal(0.005, 0.02, n), C.BENCHMARK: rng.normal(0.005, 0.025, n)})


def test_paired_draws_and_initial_wealth():
    r = _returns()
    sim, idx = SIM.paired_bootstrap(r, n_sim=100, n_months=24)
    for name in r:
        np.testing.assert_allclose(sim[name]["paths"], np.cumprod(1 + r[name].to_numpy()[idx], axis=1))
        assert sim[name]["paths"].shape == (100, 24)
    fan = SIM.fan(sim[C.STRATEGY]["paths"])
    assert len(fan) == 25 and (fan.iloc[0] == 1).all()       # month 0 = initial $1


def test_drawdown_and_summary_statistics():
    r = _returns()
    sim, _ = SIM.paired_bootstrap(r, n_sim=200, n_months=36)
    p = sim[C.STRATEGY]["paths"]
    manual_dd = [(row / np.maximum(np.maximum.accumulate(row), 1) - 1).min() for row in p]
    np.testing.assert_allclose(sim[C.STRATEGY]["max_dd"], manual_dd)
    summ, ahead = SIM.summary(sim)
    assert summ.loc["Median value of $1", C.STRATEGY] == pytest.approx(np.median(p[:, -1]))
    assert summ.loc["5th percentile (bad case)", C.STRATEGY] == pytest.approx(np.percentile(p[:, -1], 5))
    assert summ.loc["Probability of a loss", C.STRATEGY] == pytest.approx(np.mean(p[:, -1] < 1))
    assert ahead == pytest.approx(np.mean(p[:, -1] > sim[C.BENCHMARK]["paths"][:, -1]))


@pytest.mark.parametrize("n_obs, n_months", [(10, 120), (237, 125)])
def test_invalid_settings(n_obs, n_months):
    with pytest.raises(ValueError):
        SIM.block_indices(n_obs, 10, n_months, 12)
