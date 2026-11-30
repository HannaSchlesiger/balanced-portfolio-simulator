"""Deterministic, data-driven explanations. No LLM: every sentence follows from the numbers.

Wording rule: describe the selected historical sample; never claim superiority the numbers
do not show; say so openly when risk goes up or the strategy lags.
"""
import numpy as np
import pandas as pd

from src import config as C

S, B = C.STRATEGY, C.BENCHMARK


def pp(x):
    """Percentage-point difference, signed."""
    return f"{x * 100:+.2f} pp"


def _ok(*xs):
    return all(x is not None and np.isfinite(x) for x in xs)


def overview_summary(t):
    """Five questions a professor or client asks first. `t` = metrics.performance_table."""
    vol_s, vol_b = t.loc["Volatility (ann.)", S], t.loc["Volatility (ann.)", B]
    dd_s, dd_b = t.loc["Max drawdown", S], t.loc["Max drawdown", B]
    cagr_s, cagr_b = t.loc["Geometric return (CAGR)", S], t.loc["Geometric return (CAGR)", B]
    sh_s, sh_b = t.loc["Sharpe ratio", S], t.loc["Sharpe ratio", B]
    tstat = t.loc["t-stat of alpha", S]
    ir = t.loc["Information ratio (tracking error)", S]
    out = {}

    lower_vol, lower_dd = vol_s < vol_b, dd_s > dd_b
    if lower_vol and lower_dd:
        out["Did it reduce risk?"] = (f"Yes, in this sample. Volatility was {vol_s:.2%} against {vol_b:.2%}, "
                                      f"and the worst month-end loss from a peak was {dd_s:.2%} against {dd_b:.2%}.")
    elif lower_vol or lower_dd:
        out["Did it reduce risk?"] = (f"Partly. Volatility {vol_s:.2%} vs {vol_b:.2%}; maximum drawdown "
                                      f"{dd_s:.2%} vs {dd_b:.2%}. Only one of the two risk measures improved.")
    else:
        out["Did it reduce risk?"] = (f"No. Volatility {vol_s:.2%} vs {vol_b:.2%} and maximum drawdown "
                                      f"{dd_s:.2%} vs {dd_b:.2%}: the strategy was riskier in this sample.")

    if cagr_s < cagr_b:
        out["Did it give up return?"] = (f"Yes. Compound growth was {cagr_s:.2%} a year against {cagr_b:.2%} "
                                         f"({pp(cagr_s - cagr_b)} a year). $1 grew to "
                                         f"{t.loc['Value of $1 at end', S]:.2f} against {t.loc['Value of $1 at end', B]:.2f}.")
    else:
        out["Did it give up return?"] = (f"No. Compound growth was {cagr_s:.2%} a year against {cagr_b:.2%} "
                                         f"({pp(cagr_s - cagr_b)} a year).")

    sig = "not statistically significant" if _ok(tstat) and abs(tstat) < 2 else "statistically significant at |t| ≥ 2"
    rel = "higher" if sh_s > sh_b else "lower"
    out["How did it do against the benchmark?"] = (
        f"Risk-adjusted, its Sharpe ratio was {rel} ({sh_s:.3f} vs {sh_b:.3f}). In raw returns the "
        f"tracking-error information ratio was {ir:+.3f}. The alpha t-statistic of {tstat:.2f} is {sig}.")

    if lower_vol and lower_dd and cagr_s <= cagr_b:
        meaning = ("The trade-off is a smoother ride and a smaller worst-case loss in exchange for slightly lower "
                   "growth. For someone close to retirement, a smaller loss right before withdrawals begin can "
                   "matter more than a slightly higher final value.")
    elif lower_vol and lower_dd:
        meaning = "In this sample the strategy combined lower risk with at least equal growth."
    else:
        meaning = ("The main reason to hold the strategy, lower risk, is not supported in this sample. "
                   "A risk-averse investor should not rely on it under these assumptions.")
    out["What does it mean for a risk-averse investor?"] = meaning
    out["Most important limitation"] = (
        "The advantage is small, comes mostly from crash periods, and rests on one ~20-year history. "
        "It does not protect when stocks and bonds fall together, as in 2022.")
    return out


METRIC_HELP = {
    "Average return (ann.)": "12 × mean monthly return. The arithmetic average; higher than the compound rate investors experience.",
    "Geometric return (CAGR)": "(∏(1+R))^(12/T) − 1. The constant yearly rate that turns $1 into the final value.",
    "Volatility (ann.)": "√12 × standard deviation of monthly returns. How much returns vary.",
    "Sharpe ratio": "Annualized mean excess return over T-bills ÷ annualized volatility of excess returns.",
    "Max drawdown": "Largest fall from a previous peak, on month-end values. The starting $1 is the first peak.",
    "Value of $1 at end": "Value of $1 invested at the first month-end, net of trading costs.",
    "Alpha (ann.)": "12 × intercept of the excess-return regression on the 40/60 benchmark.",
    "Beta": "Slope of that regression: sensitivity to the benchmark. Not annualized.",
    "t-stat of alpha": "α / (σ(ε)/√T). Approximate: ignores the estimation error of beta.",
    "Information ratio (regression)": "12α / (√12 σ(ε)): alpha per unit of residual risk.",
    "Return difference (ann.)": "12 × mean(strategy − benchmark): the active return.",
    "Tracking error (ann.)": "√12 × std(strategy − benchmark): how far returns deviate from the benchmark.",
    "Information ratio (tracking error)": "Active return ÷ tracking error. Headline IR (formula-sheet version).",
}


def metric_reading(row, t):
    """One sentence on what the value means for the target client."""
    s, b = t.loc[row, S], t.loc[row, B] if B in t.columns else np.nan
    if not _ok(s):
        return "Not defined for this sample (zero or undefined denominator)."
    if row == "Average return (ann.)":
        return f"The strategy averaged {pp(s - b)} a year versus the benchmark before compounding."
    if row == "Geometric return (CAGR)":
        return (f"{'Lower' if s < b else 'Higher'} realised growth ({pp(s - b)} a year): "
                f"this is what a buy-and-hold client actually earned.")
    if row == "Volatility (ann.)":
        return f"{'Less' if s < b else 'More'} variable returns ({pp(s - b)}), the strategy's main design goal."
    if row == "Sharpe ratio":
        return (f"{'More' if s > b else 'Less'} excess return per unit of risk ({s - b:+.3f}). "
                "Small differences in Sharpe ratios are usually within statistical noise.")
    if row == "Max drawdown":
        return (f"The worst month-end loss was {abs(s):.1%} versus {abs(b):.1%}: "
                f"{'a smaller' if s > b else 'a larger'} loss for a client who cannot wait for a recovery.")
    if row == "Value of $1 at end":
        return f"Every $10,000 became about ${s * 10_000:,.0f} versus ${b * 10_000:,.0f}."
    if row == "Alpha (ann.)":
        return (f"After adjusting for beta, the strategy earned {s:+.2%} a year more than its benchmark exposure "
                "predicts. Check the t-statistic before treating this as skill.")
    if row == "Beta":
        return (f"A 1% benchmark excess return came with about {s:.2f}% for the strategy: "
                f"{'less' if s < 1 else 'more'} benchmark exposure on average.")
    if row == "t-stat of alpha":
        return ("|t| < 2: alpha is not statistically different from zero." if abs(s) < 2
                else "|t| ≥ 2: alpha is statistically different from zero at roughly 5%.")
    if row == "Information ratio (regression)":
        return "Beta-adjusted extra return per unit of residual risk; can differ in sign from the headline IR."
    if row == "Return difference (ann.)":
        return f"The strategy {'trailed' if s < 0 else 'beat'} the benchmark by {abs(s):.2%} a year in raw returns."
    if row == "Tracking error (ann.)":
        return f"Returns typically deviated about {s:.2%} a year from the benchmark."
    if row == "Information ratio (tracking error)":
        return ("Negative: the strategy earned less than the benchmark in raw returns, per unit of deviation."
                if s < 0 else "Positive: the strategy earned more than the benchmark per unit of deviation.")
    return ""


def scenario_change(new, ref, label_ref="the official base case"):
    """Compare two strategy columns (Series indexed by metric names)."""
    d_vol = new["Volatility (ann.)"] - ref["Volatility (ann.)"]
    d_cagr = new["Geometric return (CAGR)"] - ref["Geometric return (CAGR)"]
    d_dd = new["Max drawdown"] - ref["Max drawdown"]
    d_sh = new["Sharpe ratio"] - ref["Sharpe ratio"]
    if max(abs(d_vol), abs(d_cagr), abs(d_dd)) < 5e-5 and abs(d_sh) < 5e-4:
        return f"This scenario gives the same strategy results as {label_ref}."
    parts = []
    if d_vol < 0 and d_cagr < 0:
        parts.append(f"Compared with {label_ref}, this scenario exchanged growth ({pp(d_cagr)} CAGR) "
                     f"for lower variability ({pp(d_vol)} volatility).")
    elif d_vol > 0 and d_cagr > 0:
        parts.append(f"Compared with {label_ref}, this scenario earned more ({pp(d_cagr)} CAGR) "
                     f"by taking more risk ({pp(d_vol)} volatility).")
    elif d_vol <= 0 and d_cagr >= 0:
        parts.append(f"Compared with {label_ref}, this scenario had both higher growth ({pp(d_cagr)}) "
                     f"and lower volatility ({pp(d_vol)}) in this sample. Treat this with caution: "
                     "it is one historical path, and picking parameters after seeing it is overfitting.")
    else:
        parts.append(f"Compared with {label_ref}, this scenario had lower growth ({pp(d_cagr)}) "
                     f"and higher volatility ({pp(d_vol)}): worse on both counts.")
    if d_dd < -5e-4:
        parts.append(f"The maximum drawdown got deeper by {abs(d_dd) * 100:.2f} pp.")
    elif d_dd > 5e-4:
        parts.append(f"The maximum drawdown got shallower by {d_dd * 100:.2f} pp.")
    parts.append(f"The Sharpe ratio changed by {d_sh:+.3f}.")
    return " ".join(parts)


def vs_benchmark_sentence(t):
    sh_s, sh_b = t.loc["Sharpe ratio", S], t.loc["Sharpe ratio", B]
    ir = t.loc["Information ratio (tracking error)", S]
    if not _ok(sh_s, sh_b, ir):
        return "Some ratios are undefined for this sample."
    if sh_s > sh_b and ir < 0:
        return ("Better historical risk-adjusted return than the 40/60 benchmark, but lower raw return "
                "(negative information ratio): the gain is in risk, not in return.")
    if sh_s > sh_b and ir >= 0:
        return "Higher Sharpe ratio and a non-negative information ratio against the 40/60 benchmark in this sample."
    if sh_s <= sh_b and ir < 0:
        return "Lower Sharpe ratio and lower raw return than the 40/60 benchmark in this sample."
    return "Higher raw return but a lower Sharpe ratio than the 40/60 benchmark: more return came with more risk."


def breakeven_sentence(be, cost_bps):
    if be is None:
        return "The strategy keeps the higher Sharpe ratio for every cost level up to 100 bp tested."
    if be[0] == "already_below":
        return "The strategy's Sharpe ratio is below the benchmark's even with zero trading costs in this scenario."
    bp = be[0]
    ratio = f", i.e. {bp / cost_bps:.1f}× the assumed {cost_bps:g} bp" if cost_bps > 0 else ""
    return (f"The strategy loses its Sharpe-ratio advantage at {bp} bp per unit traded{ratio} "
            f"(Sharpe {be[1]:.4f} vs {be[2]:.4f}).")


def mc_sentences(summary, ahead, dd_label):
    s, b = summary[S], summary[B]
    return [
        f"In {ahead:.0%} of simulated periods the strategy finishes ahead of the benchmark: "
        f"{'lower risk, not higher return' if ahead < 0.5 else 'it usually ends ahead in these resampled histories'}.",
        f"A drawdown worse than −15% occurs in {s[dd_label]:.1%} of strategy paths versus {b[dd_label]:.1%} "
        "for the benchmark. For a near-retiree this matters more than the median: a deep loss just before "
        "withdrawals start cannot be waited out.",
        f"The 5th-percentile outcome is {s['5th percentile (bad case)']:.2f} vs {b['5th percentile (bad case)']:.2f} per $1; "
        f"the median is {s['Median value of $1']:.2f} vs {b['Median value of $1']:.2f}.",
    ]


def insights(t, yearly, w_held, w_min, w_max, turnover, cost_bps, be):
    """Overview 'Investment intelligence': (category, headline, body) tuples from the backtest only.

    t: performance table; yearly: calendar-year returns; w_held: SPY weight held; turnover: DataFrame
    (Strategy, Benchmark); be: breakeven result from robustness.breakeven_cost.
    """
    out = []
    dd_s, dd_b = t.loc["Max drawdown", S], t.loc["Max drawdown", B]
    if 2008 in yearly.index:
        y_s, y_b = yearly.loc[2008, S], yearly.loc[2008, B]
        body = (f"Worst month-end loss {abs(dd_s):.1%} vs {abs(dd_b):.1%} for the 40/60 benchmark. In 2008 the "
                f"strategy returned {y_s:.1%} against {y_b:.1%}.")
    else:
        body = f"Worst month-end loss {abs(dd_s):.1%} vs {abs(dd_b):.1%} for the 40/60 benchmark in this sample."
    head = ("Shallower drawdowns than the benchmark" if dd_s > dd_b else "Deeper drawdowns than the benchmark")
    out.append(("Downside protection", head, body))

    d = t.loc["Return difference (ann.)", S]
    ir = t.loc["Information ratio (tracking error)", S]
    head = f"{'Trails' if d < 0 else 'Leads'} the benchmark by {abs(d) * 100:.2f} pp a year"
    out.append(("Relative performance", head,
                f"$1 grew to {t.loc['Value of $1 at end', S]:.2f} vs {t.loc['Value of $1 at end', B]:.2f}. "
                f"Tracking-error information ratio {ir:+.3f}: the case for the strategy is risk, not return."
                if d < 0 else
                f"$1 grew to {t.loc['Value of $1 at end', S]:.2f} vs {t.loc['Value of $1 at end', B]:.2f}; "
                f"information ratio {ir:+.3f}."))

    sh_s, sh_b, tstat = t.loc["Sharpe ratio", S], t.loc["Sharpe ratio", B], t.loc["t-stat of alpha", S]
    sig = "not statistically significant" if _ok(tstat) and abs(tstat) < 2 else "statistically significant"
    out.append(("Risk-adjusted return",
                f"Sharpe ratio {sh_s:.3f} vs {sh_b:.3f}",
                f"Alpha {t.loc['Alpha (ann.)', S]:+.2%} a year with beta {t.loc['Beta', S]:.2f}; "
                f"t-statistic {tstat:.2f}, {sig}."))

    at_min = (w_held <= w_min + 1e-12).mean()
    at_max = (w_held >= w_max - 1e-12).mean()
    out.append(("Volatility regimes",
                f"Equity averaged {w_held.mean():.1%}, between {w_held.min():.0%} and {w_held.max():.0%}",
                f"At the {w_min:.0%} floor in {at_min:.0%} of months and at the {w_max:.0%} cap in {at_max:.0%}. "
                "Cutting equity after VIX spikes can also mean missing sharp rebounds."))

    to_s, to_b = 12 * turnover[S].mean(), 12 * turnover[B].mean()
    if be is None:
        be_txt = "The Sharpe advantage survives every cost up to 100 bp."
    elif be[0] == "already_below":
        be_txt = "The Sharpe ratio is below the benchmark's even without costs."
    else:
        be_txt = f"The Sharpe advantage disappears at {be[0]} bp per unit traded."
    out.append(("Transaction costs",
                f"Turnover {to_s:.0%} a year vs {to_b:.0%}",
                f"At {cost_bps:g} bp this costs about {to_s * cost_bps / 10_000:.2%} a year. {be_txt}"))

    if 2022 in yearly.index:
        out.append(("Key limitation", "No shelter when stocks and bonds fall together",
                    f"In 2022 the strategy returned {yearly.loc[2022, S]:.1%} vs {yearly.loc[2022, B]:.1%}: "
                    "moving into Treasuries does not help when rates rise."))
    else:
        out.append(("Key limitation", "One history, few crises",
                    "Results rest on a single sample with few stress episodes; treat differences as uncertain."))
    return out
