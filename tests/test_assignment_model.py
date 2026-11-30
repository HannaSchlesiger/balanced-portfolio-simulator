import numpy as np
import pandas as pd
import pytest

import assignment_model as m


def test_lagged_weights_and_month_end_cost():
    dates = pd.date_range("2007-01-01", periods=3, freq="MS")
    inputs = m.Inputs(pd.DataFrame({"SPY": [0.10, -0.05], "IEI": [0, 0]}, index=dates[1:]),
                      pd.Series(0.0, index=dates[1:]), pd.Series([20, 40, 10], index=dates), 20)
    returns, held, turnover = m.simulate(inputs)
    np.testing.assert_allclose(held, [0.4, 0.2])
    assert turnover[m.STRATEGY].iloc[0] == pytest.approx(2 * (0.44 / 1.04 - 0.2))
    assert returns[m.STRATEGY].iloc[0] == pytest.approx(0.04 - .001 * 2 * (0.44 - 0.2 * 1.04))
    assert returns[m.BENCHMARK].iloc[0] == pytest.approx(0.04 - .001 * 2 * (0.44 - 0.4 * 1.04))
    np.testing.assert_allclose(m.wealth_path(returns).iloc[0], 1)
    assert m.wealth_path(returns).index[0] == dates[0]
    no_cost, _, _ = m.simulate(inputs, cost_bps=0)
    assert no_cost[m.STRATEGY].iloc[0] == pytest.approx(0.04)


def test_regression_uses_monthly_excess_returns():
    benchmark = pd.Series([-.03, -.01, .02, .03, .04])
    rf = pd.Series([.001, .002, .003, .005, .004])
    strategy = .001 + 0.8 * (benchmark - rf) + rf
    stats = m.relative_metrics(strategy, benchmark, rf)
    assert stats["Beta"] == pytest.approx(.8)
    assert stats["Jensen’s alpha"] == pytest.approx(.012)
    assert np.isnan(stats["Information ratio (regression)"])


def test_initial_value_counts_as_drawdown_peak():
    r = pd.Series([-.12, .1])
    assert m.performance(r, pd.Series(0.0, index=r.index))["Maximum drawdown"] == pytest.approx(-.12)


def test_custom_base_keeps_benchmark_fixed_and_window_keeps_preceding_signal():
    dates = pd.date_range("2007-01-01", periods=5, freq="MS")
    returns = pd.DataFrame({"SPY": [0.10, -0.05, 0.06, 0.01], "IEI": [0.0] * 4}, index=dates[1:])
    data = m.Inputs(returns, pd.Series(0.0, index=returns.index),
                    pd.Series([20, 30, 10, 20, 20], index=dates), 20.0)
    baseline, _, _ = m.simulate(data)
    full, full_weights, _ = m.simulate(data, base=0.5)
    result, held, _ = m.simulate(data, base=0.5, start=dates[2], end=dates[3])
    pd.testing.assert_frame_equal(result, full.loc[dates[2]:dates[3]])
    pd.testing.assert_series_equal(result[m.BENCHMARK], baseline[m.BENCHMARK].loc[dates[2]:dates[3]])
    assert held.iloc[0] == pytest.approx(0.5 * 20 / 30)
    assert full_weights.iloc[2] == pytest.approx(0.6)
    with pytest.raises(ValueError, match="ordered"):
        m.simulate(data, start=dates[3], end=dates[2])
    with pytest.raises(ValueError, match="minimum"):
        m.simulate(data, base=0.7)


def test_equity_target_respects_limits():
    np.testing.assert_allclose(m.equity_target(np.array([5.0, 20.0, 90.0]), 20), [0.6, 0.4, 0.2])
    with pytest.raises(ValueError, match="positive"):
        m.equity_target(0, 20)


def test_bootstrap_pairs_blocks_and_is_reproducible():
    r = pd.Series(np.linspace(-0.04, 0.04, 15))
    frame = pd.DataFrame({"strategy": r, "benchmark": r})
    terminal, loss = m.bootstrap(frame)
    assert len(terminal) == m.BOOTSTRAP_DRAWS
    np.testing.assert_array_equal(terminal.strategy, terminal.benchmark)
    pd.testing.assert_frame_equal(terminal, m.bootstrap(frame)[0])
    assert loss.strategy == loss.benchmark
    with pytest.raises(ValueError, match="12 months"):
        m.bootstrap(frame.iloc[:11])
