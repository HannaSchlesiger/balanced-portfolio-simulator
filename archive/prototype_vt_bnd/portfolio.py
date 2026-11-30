"""Long-only, fully invested close-to-close portfolio simulations."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from config import MAX_COST_BPS

FREQUENCIES = {"Monthly": "M", "Quarterly": "Q", "Annually": "Y", "Buy and Hold": None}


@dataclass
class Backtest:
    values: pd.Series
    weights: pd.DataFrame
    trade_notional: pd.Series
    fees: pd.Series


def daily_returns(levels):
    """Calculate simple close-to-close returns, omitting the initial row."""
    return levels.pct_change(fill_method=None).iloc[1:]


def backtest(prices, weights, initial_investment=10_000, frequency="Annually", cost_bps=0):
    """Fund at the first close. Trade at the first shared close of each new period.

    Earlier holdings earn the return into the trade close. Closing weights
    reflect execution and fees, and apply to the following price interval.
    Initial funding and final valuation carry no trading charge.
    """
    target = np.asarray(weights, dtype=float)
    if (target.shape != (prices.shape[1],) or not np.isfinite(target).all()
            or (target < 0).any() or not np.isclose(target.sum(), 1, atol=1e-10, rtol=0)):
        raise ValueError("Supply one nonnegative weight per asset, summing to one.")
    target = target / target.sum()
    if not np.isfinite(initial_investment) or initial_investment <= 0:
        raise ValueError("Initial investment must be positive and finite.")
    if frequency not in FREQUENCIES:
        raise ValueError("Unknown rebalancing frequency.")
    if not np.isfinite(cost_bps) or not 0 <= cost_bps < MAX_COST_BPS:
        raise ValueError("Transaction cost must be at least zero and below 10,000 bps.")
    if (not isinstance(prices.index, pd.DatetimeIndex) or prices.index.hasnans
            or not prices.index.is_monotonic_increasing or prices.index.has_duplicates
            or len(prices) < 2):
        raise ValueError("Supply at least two unique price dates in chronological order.")
    quotes = prices.to_numpy(dtype=float)
    if not np.isfinite(quotes).all() or (quotes <= 0).any():
        raise ValueError("All aligned prices must be finite and positive.")

    dates = prices.index
    period = FREQUENCIES[frequency]
    periods = dates.to_period(period) if period else None
    positions = initial_investment * target
    values = np.empty(len(dates))
    closing_weights = np.empty_like(quotes)
    turnover = np.zeros(len(dates))
    fees = np.zeros(len(dates))
    values[0], closing_weights[0] = initial_investment, target
    rate = cost_bps / 10_000
    for i, growth in enumerate(quotes[1:] / quotes[:-1], start=1):
        positions *= growth
        gross = positions.sum()
        if (periods is not None and periods[i] != periods[i - 1]
                and not np.allclose(positions / gross, target, atol=1e-12, rtol=0)):
            # Solve net + rate × sum(|target × net − existing holdings|) = gross.
            # The left side is strictly increasing for rates below 100%.
            net = gross
            if rate:
                low, high = 0.0, gross
                for _ in range(55):
                    net = (low + high) / 2
                    if net + rate * np.abs(target * net - positions).sum() > gross:
                        high = net
                    else:
                        low = net
            new_positions = target * net
            turnover[i] = np.abs(new_positions - positions).sum()
            fees[i] = rate * turnover[i]
            positions = new_positions
        values[i] = positions.sum()
        closing_weights[i] = positions / values[i]
    return Backtest(pd.Series(values, index=dates, name="Value"),
                    pd.DataFrame(closing_weights, index=dates, columns=prices.columns),
                    pd.Series(turnover, index=dates, name="Trade notional"),
                    pd.Series(fees, index=dates, name="Fees"))
