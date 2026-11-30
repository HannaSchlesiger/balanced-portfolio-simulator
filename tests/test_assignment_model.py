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
