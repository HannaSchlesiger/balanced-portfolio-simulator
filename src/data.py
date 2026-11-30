"""Data download and validation, following notebook Section 2.

Nothing here fills gaps or invents observations: if a provider returns incomplete data,
a `DataError` is raised and the app shows the message instead of results.
"""
from dataclasses import dataclass
from io import BytesIO
import time

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from src import config as C


class DataError(RuntimeError):
    """A provider returned data that cannot support the backtest."""


@dataclass(frozen=True)
class MarketData:
    prices: pd.DataFrame          # monthly adjusted closes SPY/IEI, month-start labels (Jan 2007 ...)
    returns: pd.DataFrame         # simple monthly returns (Feb 2007 ...)
    rf: pd.Series                 # monthly risk-free rate, decimal (TB3MS / 100 / 12)
    vix_daily: pd.Series          # daily VIX closes since 1990
    signal: pd.Series             # official signal: close one trading day before month-end
    signal_same_day: pd.Series    # same-day month-end close (robustness only)
    vix_ref: float                # mean official signal 1990-2006
    tbill: pd.Series              # TB3MS in % p.a., full history (needed by the long-history check)


def _yf_close(tickers, start, end, interval="1d", attempts=3):
    """Adjusted closes from Yahoo Finance, retried because Yahoo occasionally returns gaps."""
    last_error = "no data returned"
    for attempt in range(attempts):
        try:
            raw = yf.download(list(tickers), start=start, end=end, interval=interval,
                              auto_adjust=True, progress=False, threads=False, timeout=20)
            close = raw.get("Close") if raw is not None else None
            if close is not None and not close.empty and all(t in close for t in tickers):
                close = close.loc[:, list(tickers)].sort_index()
                close.index = pd.DatetimeIndex(close.index).tz_localize(None)
                if close.notna().all().all() and (close > 0).all().all() \
                        and not close.index.has_duplicates:
                    return close
                last_error = "missing or non-positive closes"
            else:
                last_error = "a ticker is missing from the response"
        except Exception as exc:  # network errors, provider changes
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(1.5 * (attempt + 1))
    raise DataError(f"Yahoo Finance did not return complete data for {', '.join(tickers)} "
                    f"({last_error}). Please retry in a minute.")


def fetch_tbill():
    """FRED TB3MS, monthly average 3-month T-bill rate in % per year."""
    try:
        response = requests.get(C.FRED_URL, timeout=20)
        response.raise_for_status()
        tbill = pd.read_csv(BytesIO(response.content), index_col=0, parse_dates=True)["TB3MS"]
    except Exception as exc:
        raise DataError(f"FRED (TB3MS) could not be loaded ({type(exc).__name__}). "
                        "Please retry in a minute.") from exc
    return pd.to_numeric(tbill, errors="coerce")


def build_market_data(prices, vix_daily, tbill):
    """Turn raw downloads into the notebook's monthly inputs, with its safety checks."""
    expected = pd.date_range(C.START, pd.Timestamp(C.END) - pd.offsets.MonthBegin(), freq="MS")
    if set(prices.columns) != {C.EQUITY, C.BOND} or not prices.index.equals(expected):
        raise DataError("A monthly SPY or IEI price is missing from the official sample.")
    if vix_daily.empty or vix_daily.index[0].year != 1990 or not vix_daily.notna().all():
        raise DataError("The daily VIX history (needed from 1990) is incomplete.")

    # A7: shift(1) moves each close one trading day later; the last value of each month is then
    # the close of the day before the last trading day. 'MS' labels months by their first day.
    signal = vix_daily.shift(1).resample("MS").last()
    signal_same_day = vix_daily.resample("MS").last()

    reference = signal.loc[C.VIX_REF_START:C.VIX_REF_END]
    if len(reference) != 204 or reference.isna().any():
        raise DataError("The 1990-2006 VIX reference history is incomplete.")
    if signal.reindex(expected).isna().any():
        raise DataError("A monthly VIX signal is missing inside the sample.")

    returns = (prices / prices.shift(1) - 1).dropna()          # simple returns (notebook Section 2)
    rf = (tbill / 100 / 12).reindex(returns.index)             # A4: % p.a. -> decimal per month
    if rf.isna().any():
        raise DataError("FRED is missing the T-bill rate for some sample months.")
    return MarketData(prices=prices, returns=returns, rf=rf, vix_daily=vix_daily, signal=signal,
                      signal_same_day=signal_same_day, vix_ref=float(reference.mean()), tbill=tbill)


def load_market_data():
    """Official notebook inputs: monthly SPY/IEI, daily VIX from 1990, FRED TB3MS."""
    prices = _yf_close([C.EQUITY, C.BOND], C.START, C.END, interval="1mo")
    vix_daily = _yf_close([C.VIX_TICKER], C.VIX_REF_START, C.END)[C.VIX_TICKER]
    return build_market_data(prices, vix_daily, fetch_tbill())


def load_daily_returns():
    """Daily total-return series of SPY and IEI (notebook Section 6.3)."""
    daily = _yf_close([C.EQUITY, C.BOND], C.START, C.END)
    return (daily / daily.shift(1) - 1).dropna()


def load_long_history(tbill):
    """SPY and VFITX monthly from Dec 1993 (notebook Section 6.2). VFITX plays IEI's role."""
    prices = _yf_close([C.EQUITY, C.LONG_BOND], C.LONG_START, C.END, interval="1mo")
    returns = (prices / prices.shift(1) - 1).dropna().rename(columns={C.LONG_BOND: C.BOND})
    rf = (tbill / 100 / 12).reindex(returns.index)
    if rf.isna().any() or not np.isfinite(returns.to_numpy()).all():
        raise DataError("The longer history (SPY/VFITX) is incomplete.")
    return returns, rf
