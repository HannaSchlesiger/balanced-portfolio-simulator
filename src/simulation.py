"""Paired block bootstrap of the realised strategy and benchmark returns.

The random block starts are drawn exactly as in the reference implementation: a legacy NumPy generator seeded
with SEED, then one `randint(0, T - BLOCK + 1, n_blocks)` call per simulated path. The
reference's global `np.random.seed` / `np.random.randint` use the same legacy generator, so the
indices are identical (checked in tests/test_simulation.py). Only the arithmetic on the drawn
months is vectorised.
"""
import numpy as np
import pandas as pd

from src import config as C


def block_indices(n_obs, n_sim=C.N_SIM, n_months=C.N_MONTHS, block=C.BLOCK, seed=C.SEED):
    if block < 1 or n_months % block != 0:
        raise ValueError("The horizon must be a whole number of blocks.")
    if n_obs < block:
        raise ValueError(f"At least {block} historical months are needed.")
    rng = np.random.RandomState(seed)
    n_blocks = n_months // block
    idx = np.empty((n_sim, n_months), dtype=np.int64)
    offsets = np.arange(block)
    for i in range(n_sim):
        starts = rng.randint(0, n_obs - block + 1, n_blocks)       # same call as the reference
        idx[i] = (starts[:, None] + offsets).ravel()
    return idx


def _max_drawdown_paths(paths):
    peaks = np.maximum(np.maximum.accumulate(paths, axis=1), 1.0)  # starting $1 is the first peak
    return (paths / peaks - 1).min(axis=1)


def paired_bootstrap(returns, n_sim=C.N_SIM, n_months=C.N_MONTHS, block=C.BLOCK, seed=C.SEED):
    """Resample the SAME historical months for every column (strategy and benchmark).

    Returns a dict: column -> {"paths": wealth of $1 (n_sim x n_months), "max_dd": per path}.
    """
    idx = block_indices(len(returns), n_sim, n_months, block, seed)
    out = {}
    for name in returns.columns:
        r = returns[name].to_numpy()[idx]
        paths = np.cumprod(1 + r, axis=1)
        out[name] = {"paths": paths, "max_dd": _max_drawdown_paths(paths)}
    return out, idx


def summary(sim, strategy=C.STRATEGY, benchmark=C.BENCHMARK, dd_threshold=-0.15):
    rows = {}
    for name in (strategy, benchmark):
        end, dd = sim[name]["paths"][:, -1], sim[name]["max_dd"]
        rows[name] = {"Median value of $1": np.median(end),
                      "5th percentile (bad case)": np.percentile(end, 5),
                      "95th percentile (good case)": np.percentile(end, 95),
                      "Probability of a loss": np.mean(end < 1),
                      f"Probability of a drawdown worse than {dd_threshold:.0%}": np.mean(dd < dd_threshold),
                      "Median worst drawdown": np.median(dd)}
    ahead = np.mean(sim[strategy]["paths"][:, -1] > sim[benchmark]["paths"][:, -1])
    return pd.DataFrame(rows), ahead


def fan(paths, percentiles=(5, 25, 50, 75, 95)):
    """Percentiles of wealth for every month, starting with the initial $1 at month 0."""
    full = np.hstack([np.ones((paths.shape[0], 1)), paths])
    return pd.DataFrame({p: np.percentile(full, p, axis=0) for p in percentiles})
