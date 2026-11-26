import numpy as np
import pandas as pd
import pytest

import metrics as m
from portfolio import daily_returns


def test_cumulative_return_and_drawdown():
    values = pd.Series([100, 120, 90, 130, 110])
    assert m.maximum_drawdown(values) == pytest.approx(-0.25)
    np.testing.assert_allclose(m.cumulative_returns(daily_returns(values)), [0.2, -0.1, 0.3, 0.1])


def test_alpha_beta_with_daily_excess_returns():
    market = pd.Series([-0.02, -0.01, 0.01, 0.02])
    annual_rf = 0.05
    daily_rf = m.daily_risk_free(annual_rf)
    portfolio = daily_rf + 0.0002 + 1.5 * (market - daily_rf)
    assert (1 + daily_rf) ** 252 == pytest.approx(annual_rf + 1)
    assert m.beta(portfolio, market) == pytest.approx(1.5)
    assert m.jensens_alpha(portfolio, market, annual_rf) == pytest.approx(0.0002 * 252)


def test_zero_denominators_are_unavailable():
    flat = pd.Series([0.01, 0.01, 0.01])
    assert np.isnan(m.sharpe_ratio(flat))
    assert np.isnan(m.beta(flat, flat))
    assert np.isnan(m.jensens_alpha(flat, flat))
    assert np.isnan(m.information_ratio(flat, flat))


def test_calendar_returns_include_return_into_new_year():
    returns = pd.Series([0.10, 0.20, -0.10],
                        index=pd.to_datetime(["2024-12-31", "2025-01-02", "2025-01-03"]))
    assert m.annual_returns(returns).to_dict() == pytest.approx({2024: 0.1, 2025: 0.08})
    assert m.rolling_volatility(returns, window=2).iloc[-1] == pytest.approx(
        returns.iloc[-2:].std() * np.sqrt(252)
    )


def test_cagr_uses_elapsed_time():
    values = pd.Series([100, 121], index=pd.to_datetime(["2022-01-01", "2024-01-01"]))
    assert m.cagr(values) == pytest.approx(1.21 ** (365.25 / 730) - 1)
