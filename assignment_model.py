"""Monthly rules from the group's v5 notebook, sections 1–5."""
from dataclasses import dataclass
from io import BytesIO

import numpy as np
import pandas as pd
import requests
import yfinance as yf

START, END = "2007-01-01", "2026-11-01"
REFERENCE_START, REFERENCE_END = "1990-01-01", "2006-12-31"
EQUITY, BOND, VIX = "SPY", "IEI", "^VIX"
BASE, FLOOR, CAP = 0.40, 0.20, 0.60
COST_BPS = 10
ROLLING_MONTHS = 36
BOOTSTRAP_BLOCK, BOOTSTRAP_MONTHS, BOOTSTRAP_DRAWS, BOOTSTRAP_SEED = 12, 120, 10_000, 2270
STRATEGY, BENCHMARK = "VIX-managed strategy", "Fixed 40/60"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=TB3MS"


@dataclass(frozen=True)
class Inputs:
    returns: pd.DataFrame
    risk_free: pd.Series
    signal: pd.Series
    reference_vix: float


def _download(tickers, start, interval):
    raw = yf.download(tickers, start=start, end=END, interval=interval,
                      auto_adjust=True, progress=False, threads=False, timeout=15)
    closes = raw.get("Close")
    if closes is None or closes.empty or any(ticker not in closes for ticker in tickers):
        raise ValueError("Yahoo Finance returned incomplete ETF or VIX data.")
    closes = closes.loc[:, tickers].sort_index()
    closes.index = closes.index.tz_localize(None)
    if (closes.index.has_duplicates or not np.isfinite(closes.to_numpy()).all()
            or (closes <= 0).any().any()):
        raise ValueError("Yahoo Finance returned missing or invalid closes.")
    return closes


def prepare_inputs(prices, daily_vix, tbill):
    """Match the notebook's month-start labels and risk-free convention."""
    expected = pd.date_range(START, pd.Timestamp(END) - pd.offsets.MonthBegin(), freq="MS")
    if not prices.index.equals(expected) or not np.isfinite(prices.to_numpy()).all():
        raise ValueError("A monthly ETF close is missing from the assignment period.")
    if (daily_vix.empty or daily_vix.index[0].year != 1990
            or not np.isfinite(daily_vix).all() or (daily_vix <= 0).any()):
        raise ValueError("The daily VIX series or its pre-sample history is incomplete.")
    signal = daily_vix.shift(1).resample("MS").last()
    reference = signal.loc[REFERENCE_START:REFERENCE_END]
    expected_reference = pd.date_range(REFERENCE_START, REFERENCE_END, freq="MS")
    if not reference.index.equals(expected_reference) or reference.isna().any():
        raise ValueError("Pre-sample VIX history is incomplete.")
    if signal.reindex(expected).isna().any():
        raise ValueError("A monthly VIX observation is missing.")
    returns = prices.pct_change(fill_method=None).iloc[1:]
    risk_free = (tbill / 100 / 12).reindex(returns.index)
    if not np.isfinite(risk_free).all():
        raise ValueError("FRED is missing a monthly Treasury bill rate.")
    return Inputs(returns, risk_free, signal, float(reference.mean()))


def load_assignment_data():
    prices = _download([EQUITY, BOND], START, "1mo")
    daily_vix = _download([VIX], REFERENCE_START, "1d")[VIX]
    response = requests.get(FRED_URL, timeout=20)
    response.raise_for_status()
    tbill = pd.read_csv(BytesIO(response.content), index_col=0, parse_dates=True)["TB3MS"]
    return prepare_inputs(prices, daily_vix, tbill)


def _net(held, target, returns, cost):
    """Apply the notebook's two-sided cost at each month-end."""
    gross = held * returns[EQUITY] + (1 - held) * returns[BOND]
    drift = held * (1 + returns[EQUITY]) / (1 + gross)
    turnover = 2 * (target - drift).abs()
    return gross - cost * turnover * (1 + gross), turnover


def equity_target(vix, reference_vix, base=BASE, lower=FLOOR, upper=CAP):
    """Calculate a bounded SPY target given a scalar or series of VIX signals."""
    if not 0 <= lower <= base <= upper <= 1:
        raise ValueError("Set equity weights between 0% and 100%, with minimum ≤ base ≤ maximum.")
    if not np.isfinite(reference_vix) or reference_vix <= 0:
        raise ValueError("Reference VIX must be positive.")
    if not np.isfinite(vix).all() or (np.asarray(vix) <= 0).any():
        raise ValueError("VIX signals must be positive and available.")
    target = base * reference_vix / vix
    return target.clip(lower, upper) if isinstance(target, pd.Series) else np.clip(target, lower, upper)


def simulate(inputs, cost_bps=COST_BPS, lower=FLOOR, upper=CAP, *, base=BASE, start=None, end=None):
    """Run the strategy and fixed benchmark for the chosen inclusive return months."""
    if not np.isfinite(cost_bps) or not 0 <= cost_bps <= 100:
        raise ValueError("Choose trading costs between 0 and 100 basis points.")
    returns = inputs.returns
    first = pd.Timestamp(start) if start is not None else returns.index[0]
    last = pd.Timestamp(end) if end is not None else returns.index[-1]
    if first not in returns.index or last not in returns.index or first > last:
        raise ValueError("Choose an ordered range of available return months.")
    returns = returns.loc[first:last]
    targets = equity_target(inputs.signal, inputs.reference_vix, base, lower, upper)
    held = targets.shift(1).reindex(returns.index)
    if held.isna().any() or targets.reindex(returns.index).isna().any():
        raise ValueError("The strategy needs the current and preceding monthly VIX signals.")
    fixed = pd.Series(BASE, index=returns.index)
    strategy, strategy_turnover = _net(held, targets.reindex(returns.index), returns, cost_bps / 10_000)
    benchmark, benchmark_turnover = _net(fixed, fixed, returns, cost_bps / 10_000)
    return (pd.DataFrame({STRATEGY: strategy, BENCHMARK: benchmark, EQUITY: returns[EQUITY]}),
            held, pd.DataFrame({STRATEGY: strategy_turnover, BENCHMARK: benchmark_turnover}))


def wealth_path(returns):
    """Start at one at the close of the month preceding the first return."""
    anchor = returns.index[0] - pd.offsets.MonthBegin()
    return pd.concat([pd.DataFrame(1.0, index=[anchor], columns=returns.columns),
                      (1 + returns).cumprod()])


def _ratio(value, scale):
    return value / scale if np.isfinite(scale) and abs(scale) > 1e-12 else np.nan


def performance(returns, rf):
    excess = returns - rf
    wealth = (1 + returns).cumprod()
    return {
        "Annualized average return": 12 * returns.mean(),
        "CAGR": wealth.iloc[-1] ** (12 / len(returns)) - 1,
        "Annualized volatility": np.sqrt(12) * returns.std(),
        "Sharpe ratio": _ratio(12 * excess.mean(), np.sqrt(12) * excess.std()),
        "Maximum drawdown": (wealth / wealth.cummax().clip(lower=1) - 1).min(),
        "Ending wealth per $1": wealth.iloc[-1],
    }


def relative_metrics(returns, benchmark, rf):
    excess, market = returns - rf, benchmark - rf
    market_std = market.std()
    beta = excess.cov(market) / market.var() if market_std > 1e-12 else np.nan
    alpha = excess.mean() - beta * market.mean()
    residual = excess - alpha - beta * market
    active = returns - benchmark
    tracking_error = np.sqrt(12) * active.std()
    return {
        "Jensen’s alpha": 12 * alpha,
        "Beta": beta,
        "Alpha t-statistic": _ratio(alpha, residual.std() / np.sqrt(len(residual))),
        "Information ratio (regression)": _ratio(12 * alpha, np.sqrt(12) * residual.std()),
        "Annualized active return": 12 * active.mean(),
        "Annualized tracking error": tracking_error,
        "Information ratio (tracking error)": _ratio(12 * active.mean(), tracking_error),
    }


def trading_fees(net_returns, turnover, starting_values, cost_bps):
    """Recover gross pre-trade wealth from net returns and apply the same fee model."""
    cost = cost_bps / 10_000
    fee_fraction = cost * turnover
    return starting_values * (1 + net_returns) * fee_fraction / (1 - fee_fraction)


def rolling_metrics(returns, rf, window=ROLLING_MONTHS):
    """Return annualized rolling volatility and excess-return Sharpe ratios."""
    excess = returns.sub(rf, axis=0)
    scale = excess.rolling(window).std() * np.sqrt(12)
    return (returns.rolling(window).std() * np.sqrt(12),
            (12 * excess.rolling(window).mean()).div(scale.where(scale > 1e-12)))


def bootstrap(returns):
    """Repeat the notebook's 12-month paired block draws with its exact RNG seed."""
    if len(returns) < BOOTSTRAP_BLOCK:
        raise ValueError("Select at least 12 months for the block bootstrap.")
    count = BOOTSTRAP_MONTHS // BOOTSTRAP_BLOCK
    starts = np.random.RandomState(BOOTSTRAP_SEED).randint(
        0, len(returns) - BOOTSTRAP_BLOCK + 1, size=(BOOTSTRAP_DRAWS, count)
    )
    months = (starts[..., None] + np.arange(BOOTSTRAP_BLOCK)).reshape(
        BOOTSTRAP_DRAWS, BOOTSTRAP_MONTHS
    )
    paths = np.cumprod(1 + returns.to_numpy()[months], axis=1)
    peaks = np.maximum(np.maximum.accumulate(paths, axis=1), 1)
    worst = (paths / peaks - 1).min(axis=1)
    return pd.DataFrame(paths[:, -1, :], columns=returns.columns), pd.Series(
        (worst < -0.15).mean(axis=0), index=returns.columns
    )
