"""Robustness checks of notebook Section 6 (cost sensitivity, breakeven, signal timing,
limits, fixed-mix diagnostic, longer history) plus a transparent bounds-sensitivity grid."""
from dataclasses import replace

import numpy as np
import pandas as pd

from src import config as C
from src.metrics import performance
from src.portfolio import Scenario, backtest, net_of_cost, run


def cost_sensitivity(result, costs_bps=C.COST_GRID_BPS):
    """Same gross returns and turnover, different cost rates (notebook Section 6)."""
    rows = []
    g, to, rf = result.gross, result.turnover, result.rf
    for bp in costs_bps:
        s = net_of_cost(g[C.STRATEGY], to[C.STRATEGY], bp / 10_000)
        b = net_of_cost(g[C.BENCHMARK], to[C.BENCHMARK], bp / 10_000)
        ps, pb = performance(s, rf), performance(b, rf)
        rows.append({"Cost (bp)": bp,
                     "Sharpe strategy": ps["Sharpe ratio"], "Sharpe benchmark": pb["Sharpe ratio"],
                     "Average return strategy": ps["Average return (ann.)"],
                     "Average return benchmark": pb["Average return (ann.)"],
                     "CAGR strategy": ps["Geometric return (CAGR)"],
                     "CAGR benchmark": pb["Geometric return (CAGR)"],
                     "CAGR difference": ps["Geometric return (CAGR)"] - pb["Geometric return (CAGR)"],
                     "Annual cost drag strategy": 12 * bp / 10_000 * to[C.STRATEGY].mean(),
                     "Annual cost drag benchmark": 12 * bp / 10_000 * to[C.BENCHMARK].mean()})
    return pd.DataFrame(rows).set_index("Cost (bp)")


def breakeven_cost(result, max_bp=100):
    """Notebook: raise cost in 1 bp steps until the strategy's Sharpe falls below the benchmark's.

    Returns (bp, sharpe_s, sharpe_b) at the first crossing, ("already_below", ...) if the strategy
    is below at 0 bp, or None if no crossing up to `max_bp`.
    """
    g, to, rf = result.gross, result.turnover, result.rf
    for bp in range(0, max_bp + 1):
        c = bp / 10_000
        sr_s = performance(net_of_cost(g[C.STRATEGY], to[C.STRATEGY], c), rf)["Sharpe ratio"]
        sr_b = performance(net_of_cost(g[C.BENCHMARK], to[C.BENCHMARK], c), rf)["Sharpe ratio"]
        if sr_s < sr_b:
            return ("already_below" if bp == 0 else bp), sr_s, sr_b
    return None


def timing_and_bounds(data, s: Scenario):
    """Notebook Section 6.1: identical backtest with other signals or with 0-100% limits."""
    variants = {
        "Main rule (VIX day before month-end)": replace(s, signal="previous_day"),
        "Same-day month-end VIX": replace(s, signal="same_day"),
        "VIX one month older": replace(s, signal="one_month_delay"),
        "No limits on equity weight (0-100%)": replace(s, signal="previous_day", w_min=0.0, w_max=1.0),
    }
    perf, held = {}, {}
    for name, scen in variants.items():
        r = run(data, scen)
        perf[name] = performance(r.returns[C.STRATEGY], r.rf)
        held[name] = r.w_held
    base = run(data, s)
    perf["Benchmark 40/60"] = performance(base.returns[C.BENCHMARK], base.rf)
    return pd.DataFrame(perf).T, held


def fixed_mix(data, result):
    """Notebook Section 5.3: fixed weight = strategy's average held weight (known only ex post)."""
    w_avg = result.w_held.mean()
    asset_returns = data.returns.loc[result.returns.index]
    const = pd.Series(w_avg, index=asset_returns.index)
    net, _, _, _ = backtest(const, const, asset_returns, result.scenario.cost)
    table = pd.DataFrame({C.STRATEGY: performance(result.returns[C.STRATEGY], result.rf),
                          f"Fixed mix {w_avg:.1%} SPY": performance(net, result.rf),
                          C.BENCHMARK: performance(result.returns[C.BENCHMARK], result.rf)})
    return w_avg, table, net


def long_history(long_returns, rf_long, vix_signal, s: Scenario = Scenario()):
    """Notebook Section 6.2: VFITX for IEI, expanding-mean VIX reference, first return Jan 1994."""
    vix_ref_expanding = vix_signal.expanding().mean()
    w_target = (s.base * vix_ref_expanding / vix_signal).clip(s.w_min, s.w_max)
    w_held = w_target.shift(1).reindex(long_returns.index)
    w_target = w_target.reindex(long_returns.index)
    const = pd.Series(C.W_BASE, index=long_returns.index)
    strat, _, _, _ = backtest(w_held, w_target, long_returns, s.cost)
    bench, _, _, _ = backtest(const, const, long_returns, s.cost)
    table = pd.DataFrame({
        "Strategy 1994-2026": performance(strat, rf_long),
        "Benchmark 1994-2026": performance(bench, rf_long),
        "Strategy 1994-2006": performance(strat[:"2006"], rf_long[:"2006"]),
        "Benchmark 1994-2006": performance(bench[:"2006"], rf_long[:"2006"])})
    return table, pd.DataFrame({C.STRATEGY: strat, C.BENCHMARK: bench})


def bounds_grid(data, s: Scenario, mins=(0.0, 0.1, 0.2, 0.3), maxs=(0.5, 0.6, 0.7, 0.8, 1.0)):
    """Sensitivity (not optimisation) of Sharpe and max drawdown to the equity limits."""
    sharpe = pd.DataFrame(index=[f"{m:.0%}" for m in mins], columns=[f"{m:.0%}" for m in maxs], dtype=float)
    mdd = sharpe.copy()
    for lo in mins:
        for hi in maxs:
            if not lo <= s.base <= hi:
                continue
            r = run(data, replace(s, w_min=lo, w_max=hi))
            p = performance(r.returns[C.STRATEGY], r.rf)
            sharpe.loc[f"{lo:.0%}", f"{hi:.0%}"] = p["Sharpe ratio"]
            mdd.loc[f"{lo:.0%}", f"{hi:.0%}"] = p["Max drawdown"]
    bench = performance(run(data, s).returns[C.BENCHMARK], data.rf.loc[s.start:s.end])
    return sharpe, mdd, bench
