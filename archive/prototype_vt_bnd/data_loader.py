"""Download and align daily adjusted ETF closes without filling gaps."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

from config import MIN_PRICE_ROWS


class MarketDataError(ValueError):
    """The provider returned data that cannot support this backtest."""


def align_prices(raw, tickers, min_rows=MIN_PRICE_ROWS):
    """Trim non-overlapping ends and reject gaps within shared coverage."""
    if raw is None or raw.empty or any(ticker not in raw for ticker in tickers):
        raise MarketDataError("Adjusted prices are unavailable for one or both ETFs.")
    prices = raw.loc[:, list(tickers)].apply(pd.to_numeric, errors="coerce")
    prices.index = pd.DatetimeIndex(prices.index).tz_localize(None).normalize()
    prices = prices.sort_index()
    if prices.index.has_duplicates or prices.index.isna().any():
        raise MarketDataError("The provider returned invalid or duplicate trading dates.")
    prices = prices.where(np.isfinite(prices) & (prices > 0))
    if prices.notna().sum().min() == 0:
        raise MarketDataError("One or both ETFs have no usable adjusted prices.")
    start = max(prices[ticker].first_valid_index() for ticker in tickers)
    end = min(prices[ticker].last_valid_index() for ticker in tickers)
    aligned = prices.loc[start:end]
    if aligned.isna().any().any():
        raise MarketDataError("Adjusted prices have missing observations inside the shared period.")
    if len(aligned) < min_rows:
        raise MarketDataError(f"Choose a period with at least {min_rows} shared trading closes.")
    return aligned


def load_prices(tickers, start, end):
    """Request adjusted Close data through the inclusive end date."""
    import yfinance as yf

    if start >= end or end > date.today():
        raise MarketDataError("Choose a start date before the end date, ending today or earlier.")
    if len(tickers) != 2 or len(set(tickers)) != 2:
        raise MarketDataError("Configure two distinct ETF tickers.")
    try:
        raw = yf.download(list(tickers), start=start, end=end + timedelta(days=1),
                          interval="1d", auto_adjust=True, keepna=True,
                          progress=False, threads=False, timeout=15)
    except Exception as error:
        raise MarketDataError("Yahoo Finance could not be reached. Try again shortly.") from error
    if raw is None or "Close" not in raw:
        raise MarketDataError("Yahoo Finance returned no adjusted closes. Check the dates and tickers, or retry.")
    return align_prices(raw["Close"], tickers)
