"""Shared fixtures: a deterministic synthetic market with the exact shape of the real data."""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import config as C  # noqa: E402
from src.data import build_market_data  # noqa: E402


def synthetic_raw(seed=7):
    rng = np.random.default_rng(seed)
    months = pd.date_range(C.START, pd.Timestamp(C.END) - pd.offsets.MonthBegin(), freq="MS")
    spy = 100 * np.cumprod(1 + rng.normal(0.008, 0.045, len(months)))
    iei = 60 * np.cumprod(1 + rng.normal(0.002, 0.012, len(months)))
    prices = pd.DataFrame({"IEI": iei, "SPY": spy}, index=months)
    days = pd.bdate_range("1990-01-02", pd.Timestamp(C.END) - pd.offsets.Day(1))
    log_vix = np.empty(len(days))
    log_vix[0] = np.log(19)
    for i in range(1, len(days)):   # mean-reverting log VIX with occasional spikes
        log_vix[i] = log_vix[i - 1] + 0.02 * (np.log(19) - log_vix[i - 1]) + rng.normal(0, 0.06)
    vix = pd.Series(np.exp(log_vix), index=days, name="^VIX")
    tbill = pd.Series(rng.uniform(0, 5, len(pd.date_range("1990-01-01", C.END, freq="MS"))),
                      index=pd.date_range("1990-01-01", C.END, freq="MS"), name="TB3MS")
    return prices, vix, tbill


@pytest.fixture(scope="session")
def raw():
    return synthetic_raw()


@pytest.fixture(scope="session")
def market(raw):
    return build_market_data(*raw)
