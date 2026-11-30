"""Allocation rule and backtest, transcribed from notebook Sections 3-4.

Timeline for each month t (labelled by its first day, like the monthly price data):
  1. signal observed: VIX close one trading day before the last trading day of month t
  2. target set:      w_target[t] = clip(W_BASE * VIX_ref / VIX_signal[t], W_MIN, W_MAX)
  3. trade:           at the last close of month t, from the drifted weight to w_target[t]
  4. hold:            w_held[t+1] = w_target[t] earns the return of month t+1
"""
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

from src import config as C


@dataclass(frozen=True)
class Scenario:
    """Every user-changeable assumption. Defaults = the official notebook base case."""
    base: float = C.W_BASE
    w_min: float = C.W_MIN
    w_max: float = C.W_MAX
    cost_bps: float = C.COST_BPS
    start: str = "2007-02"            # first return month (YYYY-MM)
    end: str = "2026-10"              # last return month (YYYY-MM)
    signal: str = "previous_day"

    @property
    def cost(self):
        return self.cost_bps / 10_000

    def is_official(self):
        return self == Scenario()

    def describe(self):
        return (f"{pd.Timestamp(self.start):%b %Y}–{pd.Timestamp(self.end):%b %Y} · base {self.base:.0%} · "
                f"limits {self.w_min:.0%}–{self.w_max:.0%} · {self.cost_bps:g} bp · "
                f"{'official signal' if self.signal == 'previous_day' else C.SIGNALS[self.signal].split(' (')[0]}")

    def as_dict(self):
        return asdict(self)


def validate(s: Scenario, returns_index):
    """Return a list of problems (empty = valid)."""
    problems = []
    if not 0 <= s.w_min <= s.base <= s.w_max <= 1:
        problems.append("Equity weights must satisfy 0% ≤ minimum ≤ base ≤ maximum ≤ 100%.")
    if not 0 <= s.cost_bps <= 100:
        problems.append("Transaction costs must be between 0 and 100 basis points.")
    if s.signal not in C.SIGNALS:
        problems.append("Unknown signal timing.")
    first, last = pd.Timestamp(s.start), pd.Timestamp(s.end)
    if first not in returns_index or last not in returns_index:
        problems.append("Start and end must be months inside the Feb 2007 – Oct 2026 sample.")
    elif first > last:
        problems.append("The start month must not be after the end month.")
    elif len(returns_index[(returns_index >= first) & (returns_index <= last)]) < 12:
        problems.append("Select at least 12 return months.")
    return problems


def equity_target(vix, vix_ref, base=C.W_BASE, w_min=C.W_MIN, w_max=C.W_MAX):
    """A6: w = clip(base * VIX_ref / VIX, w_min, w_max). Works on scalars, arrays and Series."""
    w_free = base * vix_ref / vix
    return w_free.clip(w_min, w_max) if isinstance(w_free, pd.Series) else np.clip(w_free, w_min, w_max)


def net_of_cost(gross, turnover, cost):
    """Cost = cost rate x value traded; turnover is a share of the month-end value (1 + gross)."""
    return gross - cost * turnover * (1 + gross)


def backtest(w_held, w_new, returns, cost):
    """Notebook Section 4, unchanged. Returns net return, gross return, turnover and drifted weight."""
    gross = w_held * returns[C.EQUITY] + (1 - w_held) * returns[C.BOND]
    w_drift = w_held * (1 + returns[C.EQUITY]) / (1 + gross)     # SPY weight at month-end, before trading
    turnover = 2 * (w_new - w_drift).abs()                        # value sold + value bought (two-sided)
    return net_of_cost(gross, turnover, cost), gross, turnover, w_drift


def select_signal(data, signal):
    if signal == "previous_day":
        return data.signal
    if signal == "same_day":
        return data.signal_same_day
    if signal == "one_month_delay":
        return data.signal.shift(1)
    raise ValueError(signal)


@dataclass
class BacktestResult:
    scenario: Scenario
    returns: pd.DataFrame         # net monthly returns: Strategy, Benchmark 40/60, SPY (+ matched static)
    gross: pd.DataFrame
    turnover: pd.DataFrame
    w_held: pd.Series             # SPY weight held during each month
    w_target: pd.Series           # SPY target set at that month's end
    w_free: pd.Series             # unclipped weight held (before limits)
    w_drift: pd.Series            # SPY weight at month-end before trading
    signal: pd.Series             # VIX signal that set w_held (observed at the previous month-end)
    rf: pd.Series
    vix_ref: float

    @property
    def wealth(self):
        return wealth_path(self.returns)


def run(data, s: Scenario, matched_static=False):
    """Backtest one scenario. The official 40/60 benchmark is never redefined."""
    returns = data.returns.loc[pd.Timestamp(s.start):pd.Timestamp(s.end)]
    signal = select_signal(data, s.signal)
    w_free_all = s.base * data.vix_ref / signal
    w_target_all = w_free_all.clip(s.w_min, s.w_max)
    # A7: the weight decided at the end of month t is held during month t+1 (shift(1): no look-ahead)
    w_held = w_target_all.shift(1).reindex(returns.index)
    w_target = w_target_all.reindex(returns.index)
    if w_held.isna().any() or w_target.isna().any():
        raise ValueError("A VIX signal needed for the selected months is missing.")

    const = pd.Series(C.W_BASE, index=returns.index)            # official benchmark: always 40% SPY
    net_s, gross_s, to_s, drift_s = backtest(w_held, w_target, returns, s.cost)
    net_b, gross_b, to_b, _ = backtest(const, const, returns, s.cost)
    out = {C.STRATEGY: net_s, C.BENCHMARK: net_b, C.MARKET: returns[C.EQUITY]}
    gross = {C.STRATEGY: gross_s, C.BENCHMARK: gross_b}
    turnover = {C.STRATEGY: to_s, C.BENCHMARK: to_b}
    if matched_static and abs(s.base - C.W_BASE) > 1e-12:
        name = matched_name(s.base)
        fixed = pd.Series(s.base, index=returns.index)
        out[name], gross[name], turnover[name], _ = backtest(fixed, fixed, returns, s.cost)
    return BacktestResult(
        scenario=s, returns=pd.DataFrame(out), gross=pd.DataFrame(gross),
        turnover=pd.DataFrame(turnover), w_held=w_held, w_target=w_target,
        w_free=w_free_all.shift(1).reindex(returns.index), w_drift=drift_s,
        signal=signal.shift(1).reindex(returns.index), rf=data.rf.reindex(returns.index),
        vix_ref=data.vix_ref)


def matched_name(base):
    return f"Matched static {base:.0%}/{1 - base:.0%}"


def wealth_path(returns):
    """Value of $1, with a first row of 1 at the month-end before the first return (notebook 5.1)."""
    anchor = returns.index[0] - pd.offsets.MonthBegin()
    start = pd.DataFrame(1.0, index=[anchor], columns=returns.columns)
    return pd.concat([start, (1 + returns).cumprod()])


def daily_wealth(daily_returns, months, w_held, turnover, cost):
    """Notebook Section 6.3: buy-and-hold inside each month, same monthly weights and costs."""
    value, paths = 1.0, []
    for month in months:
        d = daily_returns.loc[f"{month:%Y-%m}"]
        w = w_held[month]
        growth = w * (1 + d[C.EQUITY]).cumprod() + (1 - w) * (1 + d[C.BOND]).cumprod()
        path = value * growth
        value = path.iloc[-1] * (1 - cost * turnover[month])     # month-end cost, as in net_of_cost()
        path.iloc[-1] = value
        paths.append(path)
    return pd.concat(paths)


def dollar_costs(result, initial):
    """Estimated trading cost in USD per month: cost x turnover x pre-trade month-end value."""
    wealth = result.wealth
    start_value = wealth.shift(1).loc[result.returns.index] * initial
    cols = list(result.turnover.columns)
    pre_trade = start_value[cols] * (1 + result.gross[cols])
    return pre_trade * result.turnover[cols] * result.scenario.cost
