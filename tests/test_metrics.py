"""Annualisation, excess returns, drawdowns, undefined ratios and benchmark identities."""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import metrics as M
from src.portfolio import Scenario, run


def test_annualisation_conventions():
    r = pd.Series([0.01, 0.02, -0.01, 0.03])
    rf = pd.Series([0.001] * 4)
    p = M.performance(r, rf)
    assert p["Average return (ann.)"] == pytest.approx(12 * r.mean())
    assert p["Volatility (ann.)"] == pytest.approx(np.sqrt(12) * r.std(ddof=1))
    assert p["Geometric return (CAGR)"] == pytest.approx((1 + r).prod() ** (12 / 4) - 1)
    ex = r - rf
    assert p["Sharpe ratio"] == pytest.approx(12 * ex.mean() / (np.sqrt(12) * ex.std()))


def test_regression_recovers_alpha_and_beta():
    rng = np.random.default_rng(1)
    bench = pd.Series(rng.normal(0.005, 0.03, 120))
    rf = pd.Series(rng.uniform(0, 0.003, 120))
    strat = rf + 0.001 + 0.8 * (bench - rf)                    # no noise: exact fit
    s = M.alpha_beta_ir(strat, bench, rf)
    assert s["Beta"] == pytest.approx(0.8)
    assert s["Alpha (ann.)"] == pytest.approx(0.012)           # 12 x monthly alpha, beta not annualised
    assert np.isnan(s["t-stat of alpha"]) and np.isnan(s["Information ratio (regression)"])


def test_tracking_error_ir():
    r, b = pd.Series([0.02, 0.01, 0.03]), pd.Series([0.01, 0.01, 0.01])
    d = r - b
    s = M.tracking_error_ir(r, b)
    assert s["Information ratio (tracking error)"] == pytest.approx(12 * d.mean() / (np.sqrt(12) * d.std()))


def test_undefined_ratios_are_nan_not_zero():
    """Undefined ratios are NaN (shown as an en dash), never zero."""
    flat = pd.Series([0.01] * 6)
    assert np.isnan(M.performance(flat, pd.Series([0.01] * 6))["Sharpe ratio"])
    assert np.isnan(M.alpha_beta_ir(flat, flat, flat * 0)["Beta"])
    assert np.isnan(M.tracking_error_ir(flat, flat)["Information ratio (tracking error)"])
    assert M.fmt_value("Sharpe ratio", np.nan) == "–"


def test_initial_wealth_is_first_peak():
    assert M.max_drawdown(pd.Series([-0.10, 0.05])) == pytest.approx(-0.10)
    w = pd.Series([1.0, 0.9, 0.95, 1.1, 0.99], index=pd.date_range("2020-01-01", periods=5, freq="MS"))
    assert M.drawdown_series(w).min() == pytest.approx(-0.10)


def test_drawdown_episodes():
    idx = pd.date_range("2020-01-01", periods=7, freq="MS")
    w = pd.Series([1.0, 1.2, 0.9, 1.0, 1.25, 1.1, 1.15], index=idx)
    ep = M.drawdown_episodes(w)
    first = ep.iloc[0]
    assert first["Depth"] == pytest.approx(0.9 / 1.2 - 1)
    assert first["Peak"] == idx[1] and first["Trough"] == idx[2] and first["Recovery"] == idx[4]
    assert pd.isna(ep.iloc[1]["Recovery"])                     # still under water at the end


def test_benchmark_identity(market):
    r = run(market, Scenario())
    t = M.performance_table(r.returns, r.rf)
    assert t.loc["Alpha (ann.)", C.BENCHMARK] == 0 and t.loc["Beta", C.BENCHMARK] == 1
    self_reg = M.alpha_beta_ir(r.returns[C.BENCHMARK], r.returns[C.BENCHMARK], r.rf)
    assert self_reg["Beta"] == pytest.approx(1) and self_reg["Alpha (ann.)"] == pytest.approx(0, abs=1e-15)
    assert pd.isna(t.loc["Beta", C.MARKET])                    # SPY is context only


def test_calendar_returns_flag_partial_years(market):
    r = run(market, Scenario())
    y = M.calendar_returns(r.returns)
    assert y.loc[2007, "Months"] == 11 and y.loc[2026, "Months"] == 10 and y.loc[2015, "Months"] == 12


def test_quantstats_cross_check(market):
    qs = pytest.importorskip("quantstats")
    r = run(market, Scenario())
    for n in (C.STRATEGY, C.BENCHMARK):
        ours = M.performance(r.returns[n], r.rf)
        assert qs.stats.sharpe(r.returns[n] - r.rf, periods=12) == pytest.approx(ours["Sharpe ratio"], rel=1e-9)
        # quantstats measures drawdowns from the first month-end; equal unless month 1 is in the worst drawdown
        assert qs.stats.max_drawdown(r.returns[n]) == pytest.approx(ours["Max drawdown"], abs=0.02)
