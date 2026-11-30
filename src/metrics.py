"""Performance measures, transcribed from notebook Section 5.

The only change to the notebook: ratios with a zero (or undefined) denominator return NaN,
which the app shows as "N/A", instead of dividing by zero.
"""
import numpy as np
import pandas as pd

from src import config as C

PCT_ROWS = {"Average return (ann.)", "Geometric return (CAGR)", "Volatility (ann.)", "Max drawdown",
            "Alpha (ann.)", "Return difference (ann.)", "Tracking error (ann.)"}


def _div(num, den):
    return num / den if np.isfinite(den) and abs(den) > 1e-12 else np.nan


def max_drawdown(r):
    w = (1 + r).cumprod()
    peak = w.cummax().clip(lower=1)             # the starting $1 counts as the first peak
    return (w / peak - 1).min()


def performance(r, rf):
    ex = r - rf
    return {"Average return (ann.)": 12 * r.mean(),
            "Geometric return (CAGR)": (1 + r).prod() ** (12 / len(r)) - 1,
            "Volatility (ann.)": np.sqrt(12) * r.std(),
            "Sharpe ratio": _div(12 * ex.mean(), np.sqrt(12) * ex.std()),
            "Max drawdown": max_drawdown(r),
            "Value of $1 at end": (1 + r).prod()}


def alpha_beta_ir(r, r_b, rf):
    """Regression r - rf = alpha + beta (r_b - rf) + eps. Alpha x 12, beta not annualized."""
    y, x = r - rf, r_b - rf
    beta = _div(y.cov(x), x.var())
    alpha = y.mean() - beta * x.mean()
    eps = y - alpha - beta * x
    return {"Alpha (ann.)": 12 * alpha,
            "Beta": beta,
            "t-stat of alpha": _div(alpha, eps.std() / np.sqrt(len(eps))),
            "Information ratio (regression)": _div(12 * alpha, np.sqrt(12) * eps.std())}


def tracking_error_ir(r, r_b):
    d = r - r_b
    return {"Return difference (ann.)": 12 * d.mean(),
            "Tracking error (ann.)": np.sqrt(12) * d.std(),
            "Information ratio (tracking error)": _div(12 * d.mean(), np.sqrt(12) * d.std())}


def performance_table(returns, rf):
    """Notebook table: one column per portfolio; relative measures vs the 40/60 benchmark."""
    table = pd.DataFrame({name: performance(returns[name], rf) for name in returns.columns})
    bench = returns[C.BENCHMARK]
    for name in returns.columns:
        if name in (C.BENCHMARK, C.MARKET):
            continue
        for k, v in {**alpha_beta_ir(returns[name], bench, rf), **tracking_error_ir(returns[name], bench)}.items():
            table.loc[k, name] = v
    table.loc["Alpha (ann.)", C.BENCHMARK] = 0.0       # benchmark against itself, by definition
    table.loc["Beta", C.BENCHMARK] = 1.0
    return table


def fmt_value(row, x, pct_digits=2):
    if x is None or pd.isna(x):
        return "N/A"
    if row in PCT_ROWS:
        return f"{x:.{pct_digits}%}"
    if row == "Value of $1 at end":
        return f"{x:.3f}"
    return f"{x:.3f}"


def fmt_table(table):
    out = table.copy().astype(object)
    for row in table.index:
        for col in table.columns:
            out.loc[row, col] = fmt_value(row, table.loc[row, col])
    return out


def drawdown_series(wealth):
    """Drawdown from the running peak; `wealth` already starts at $1 (first high-water mark)."""
    return wealth / wealth.cummax().clip(lower=1) - 1


def drawdown_episodes(wealth, top=5):
    """Peak, trough, recovery dates and depth of the deepest drawdown episodes."""
    dd = drawdown_series(wealth)
    episodes, in_dd, peak_date = [], False, wealth.index[0]
    running_peak = wealth.iloc[0]
    for date, value in wealth.items():
        if value >= running_peak:
            if in_dd:
                episodes.append((peak_date, date))
                in_dd = False
            running_peak, peak_date = value, date
        else:
            in_dd = True
    if in_dd:
        episodes.append((peak_date, None))
    rows = []
    for peak, recovery in episodes:
        window = dd.loc[peak:recovery] if recovery is not None else dd.loc[peak:]
        trough = window.idxmin()
        rows.append({"Peak": peak, "Trough": trough, "Recovery": recovery, "Depth": window.min(),
                     "Months peak→trough": _months(peak, trough),
                     "Months to recover": _months(trough, recovery) if recovery is not None else None})
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    return frame.sort_values("Depth").head(top).reset_index(drop=True)


def _months(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month)


def calendar_returns(returns):
    """Compounded calendar-year returns and the number of months in each year (partial years < 12)."""
    yearly = (1 + returns).groupby(returns.index.year).prod() - 1
    yearly["Months"] = returns.groupby(returns.index.year).size()
    return yearly


def rolling(returns, rf, window=C.ROLL):
    """Rolling Sharpe ratios, volatility, beta vs benchmark and active return (notebook 5.5)."""
    ex = returns.sub(rf, axis=0)
    sharpe = (12 * ex.rolling(window).mean()) / (np.sqrt(12) * ex.rolling(window).std())
    vol = np.sqrt(12) * returns.rolling(window).std()
    ex_s, ex_b = ex[C.STRATEGY], ex[C.BENCHMARK]
    beta = ex_s.rolling(window).cov(ex_b) / ex_b.rolling(window).var()
    active = 12 * (returns[C.STRATEGY] - returns[C.BENCHMARK]).rolling(window).mean()
    return {"sharpe": sharpe, "vol": vol, "beta": beta, "active": active}


def period_return(returns, start, end):
    seg = returns.loc[start:end]
    return (1 + seg).prod() - 1, seg
