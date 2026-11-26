import numpy as np
import pandas as pd
import pytest

from data_loader import MarketDataError, align_prices
from portfolio import backtest


@pytest.fixture
def prices():
    return pd.DataFrame({"Equity": [100, 150, 200, 220], "Bond": [100, 100, 100, 90]},
                        index=pd.to_datetime(["2024-12-27", "2024-12-30", "2025-01-02", "2025-01-03"]))


@pytest.mark.parametrize("weights", [(0.8, 0.3), (-0.1, 1.1), (np.nan, 1), (1,)])
def test_invalid_weights(prices, weights):
    with pytest.raises(ValueError, match="summing to one"):
        backtest(prices, weights)


@pytest.mark.parametrize("settings", [{"initial_investment": 0}, {"frequency": "Daily"},
                                      {"cost_bps": -1}, {"cost_bps": 10000}])
def test_invalid_settings(prices, settings):
    with pytest.raises(ValueError):
        backtest(prices, (0.6, 0.4), **settings)


@pytest.mark.parametrize("column, weights", [("Equity", (1, 0)), ("Bond", (0, 1))])
def test_pure_allocations_match_benchmark(prices, column, weights):
    result = backtest(prices, weights, cost_bps=20)
    np.testing.assert_allclose(result.values / 10_000, prices[column] / prices[column].iloc[0])
    assert result.fees.sum() == 0


def test_initial_value_drift_and_rebalancing(prices):
    annual = backtest(prices, (0.6, 0.4), initial_investment=100)
    hold = backtest(prices, (0.6, 0.4), initial_investment=100, frequency="Buy and Hold")
    assert annual.values.iloc[0] == 100
    np.testing.assert_allclose(annual.weights.sum(axis=1), 1)
    assert annual.weights.iloc[1, 0] == pytest.approx(90 / 130)
    assert annual.weights.iloc[2, 0] == pytest.approx(0.6)
    assert annual.values.iloc[2] == pytest.approx(160)
    assert annual.values.iloc[3] == pytest.approx(163.2)
    assert hold.weights.iloc[2, 0] == pytest.approx(0.75)


@pytest.mark.parametrize("frequency, trade_rows", [
    ("Monthly", [1, 2, 3]), ("Quarterly", [2, 3]), ("Annually", [3]), ("Buy and Hold", []),
])
def test_rebalance_period_boundaries(frequency, trade_rows):
    quotes = pd.DataFrame({"Equity": [100, 120, 144, 173], "Bond": [100] * 4},
                          index=pd.to_datetime(["2024-02-29", "2024-03-01", "2024-04-01", "2025-01-02"]))
    result = backtest(quotes, (0.6, 0.4), frequency=frequency)
    assert np.flatnonzero(result.trade_notional).tolist() == trade_rows


def test_fees_apply_to_actual_post_fee_trade_notional(prices):
    result = backtest(prices, (0.6, 0.4), initial_investment=100, cost_bps=100)
    net = result.values.iloc[2]
    traded = abs(0.6 * net - 120) + abs(0.4 * net - 40)
    assert result.trade_notional.iloc[2] == pytest.approx(traded)
    assert result.fees.iloc[2] == pytest.approx(traded * 0.01)
    assert net + result.fees.iloc[2] == pytest.approx(160)
    assert result.fees.iloc[[0, 1, 3]].sum() == 0


def test_alignment_trims_edge_and_preserves_requested_asset_order(prices):
    prices.iloc[0, 0] = np.nan
    aligned = align_prices(prices, ("Bond", "Equity"), min_rows=3)
    pd.testing.assert_frame_equal(aligned, prices.iloc[1:][["Bond", "Equity"]])


def test_missing_interior_observation_is_rejected(prices):
    prices.iloc[1, 0] = np.nan
    with pytest.raises(MarketDataError, match="missing observations"):
        align_prices(prices, ("Equity", "Bond"), min_rows=2)
    with pytest.raises(ValueError, match="finite and positive"):
        backtest(prices, (0.6, 0.4))


def test_insufficient_shared_prices(prices):
    with pytest.raises(MarketDataError, match="at least 21"):
        align_prices(prices, ("Equity", "Bond"))
