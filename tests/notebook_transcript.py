"""Verbatim copies of the calculation code in FM_group_assignment_backtest_v5.ipynb.

The tests run these notebook functions and the app's `src/` engine on IDENTICAL inputs and
require identical outputs. Only the plotting/printing lines are left out; variable names and
operations are unchanged (cells 8, 10, 12, 14, 18, 24, 38, 40, 44, 50).
"""
import numpy as np
import pandas as pd


# cell 14
def net_of_cost(gross, turnover, cost):
    return gross - cost * turnover * (1 + gross)


def backtest(w_held, w_new, returns, cost):
    gross = w_held * returns['SPY'] + (1 - w_held) * returns['IEI']
    w_drift = w_held * (1 + returns['SPY']) / (1 + gross)
    turnover = 2 * (w_new - w_drift).abs()
    net = net_of_cost(gross, turnover, cost)
    return net, gross, turnover


# cell 18
def max_drawdown(r):
    w = (1 + r).cumprod()
    peak = w.cummax().clip(lower=1)
    return (w / peak - 1).min()


def performance(r, rf):
    ex = r - rf
    return {'Average return (ann.)': 12 * r.mean(),
            'Geometric return (CAGR)': (1 + r).prod() ** (12 / len(r)) - 1,
            'Volatility (ann.)': np.sqrt(12) * r.std(),
            'Sharpe ratio': 12 * ex.mean() / (np.sqrt(12) * ex.std()),
            'Max drawdown': max_drawdown(r),
            'Value of $1 at end': (1 + r).prod()}


def alpha_beta_ir(r, r_b, rf):
    y, x = r - rf, r_b - rf
    beta = y.cov(x) / x.var()
    alpha = y.mean() - beta * x.mean()
    eps = y - alpha - beta * x
    return {'Alpha (ann.)': 12 * alpha,
            'Beta': beta,
            't-stat of alpha': alpha / (eps.std() / np.sqrt(len(eps))),
            'Information ratio (regression)': 12 * alpha / (np.sqrt(12) * eps.std())}


def tracking_error_ir(r, r_b):
    d = r - r_b
    return {'Return difference (ann.)': 12 * d.mean(),
            'Tracking error (ann.)': np.sqrt(12) * d.std(),
            'Information ratio (tracking error)': 12 * d.mean() / (np.sqrt(12) * d.std())}


def notebook_pipeline(prices, vix_daily, tbill, START, END, W_BASE=0.40, W_MIN=0.20, W_MAX=0.60,
                      VIX_REF_START='1990-01-01', VIX_REF_END='2006-12-31', COST=0.0010):
    """Cells 5-24 and 38-40 with the downloads replaced by the given inputs."""
    vix = vix_daily.shift(1).resample('MS').last()
    vix_month_end = vix_daily.resample('MS').last()
    returns = prices / prices.shift(1) - 1
    returns = returns.dropna()
    rf = (tbill / 100 / 12).reindex(returns.index)
    vix_ref = vix[VIX_REF_START:VIX_REF_END].mean()
    w_free = W_BASE * vix_ref / vix
    w_target = w_free.clip(W_MIN, W_MAX)
    w_spy = w_target.shift(1).reindex(returns.index)
    w_target = w_target.reindex(returns.index)
    w_avg = w_spy.mean()
    const = pd.Series(W_BASE, index=returns.index)
    strategy, strategy_gross, turnover_s = backtest(w_spy, w_target, returns, COST)
    benchmark, benchmark_gross, turnover_b = backtest(const, const, returns, COST)
    spy = returns['SPY']
    table = pd.DataFrame({'Strategy': performance(strategy, rf),
                          'Benchmark 40/60': performance(benchmark, rf),
                          'SPY': performance(spy, rf)})
    vs_bench = {**alpha_beta_ir(strategy, benchmark, rf), **tracking_error_ir(strategy, benchmark)}
    for measure, value in vs_bench.items():
        table.loc[measure, 'Strategy'] = value
    table.loc['Alpha (ann.)', 'Benchmark 40/60'] = 0.0
    table.loc['Beta', 'Benchmark 40/60'] = 1.0
    const_avg = pd.Series(w_avg, index=returns.index)
    fixed_mix, _, _ = backtest(const_avg, const_avg, returns, COST)

    breakeven = None
    for c in np.arange(0, 0.0101, 0.0001):
        sr_s = performance(net_of_cost(strategy_gross, turnover_s, c), rf)['Sharpe ratio']
        sr_b = performance(net_of_cost(benchmark_gross, turnover_b, c), rf)['Sharpe ratio']
        if sr_s < sr_b:
            breakeven = c
            break

    def run_rule(vix_signal, w_min=W_MIN, w_max=W_MAX):
        w_t = (W_BASE * vix_ref / vix_signal).clip(w_min, w_max)
        w_held = w_t.shift(1).reindex(returns.index)
        net, gross, turnover = backtest(w_held, w_t.reindex(returns.index), returns, COST)
        return performance(net, rf), w_held

    robust = {}
    for name, signal, lo, hi in [('Main rule (VIX day before month-end)', vix, W_MIN, W_MAX),
                                 ('Same-day month-end VIX', vix_month_end, W_MIN, W_MAX),
                                 ('VIX one month older', vix.shift(1), W_MIN, W_MAX),
                                 ('No limits on equity weight (0-100%)', vix, 0, 1)]:
        robust[name], _ = run_rule(signal, lo, hi)
    return dict(vix=vix, vix_ref=vix_ref, returns=returns, rf=rf, w_spy=w_spy, w_target=w_target,
                strategy=strategy, benchmark=benchmark, strategy_gross=strategy_gross,
                turnover_s=turnover_s, turnover_b=turnover_b, table=table, w_avg=w_avg,
                fixed_mix=fixed_mix, breakeven=breakeven, robust=robust)


# cell 50 (global legacy RNG, exactly as in the notebook)
def notebook_monte_carlo(strategy, benchmark, N_SIM, N_MONTHS, BLOCK, SEED):
    np.random.seed(SEED)
    n_blocks = N_MONTHS // BLOCK
    paths_s = np.zeros((N_SIM, N_MONTHS))
    paths_b = np.zeros((N_SIM, N_MONTHS))
    dd_s = np.zeros(N_SIM)
    dd_b = np.zeros(N_SIM)
    for i in range(N_SIM):
        starts = np.random.randint(0, len(strategy) - BLOCK + 1, n_blocks)
        months = np.concatenate([np.arange(s, s + BLOCK) for s in starts])
        r_s = strategy.iloc[months]
        r_b = benchmark.iloc[months]
        paths_s[i] = (1 + r_s).cumprod()
        paths_b[i] = (1 + r_b).cumprod()
        dd_s[i] = max_drawdown(r_s)
        dd_b[i] = max_drawdown(r_b)
    return paths_s, paths_b, dd_s, dd_b
