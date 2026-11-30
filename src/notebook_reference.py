"""Values printed in the saved outputs of FM_group_assignment_backtest_v5.ipynb.

Used ONLY to check that the app reproduces the notebook (Methodology page and tests); never
displayed as results. Each entry: (value as printed, number of decimals, unit).
"""
PRINTED = {
    "Reference VIX (1990-2006)": (18.99, 2, "num"),
    "Average equity weight held": (42.9, 1, "pct"),
    "Strategy: average return": (5.95, 2, "pct"),
    "Benchmark: average return": (6.27, 2, "pct"),
    "Strategy: CAGR": (5.94, 2, "pct"),
    "Benchmark: CAGR": (6.24, 2, "pct"),
    "Strategy: volatility": (5.86, 2, "pct"),
    "Benchmark: volatility": (6.38, 2, "pct"),
    "Strategy: Sharpe ratio": (0.751, 3, "num"),
    "Benchmark: Sharpe ratio": (0.738, 3, "num"),
    "Strategy: max drawdown": (-15.88, 2, "pct"),
    "Benchmark: max drawdown": (-17.59, 2, "pct"),
    "Strategy: value of $1": (3.124, 3, "num"),
    "Benchmark: value of $1": (3.302, 3, "num"),
    "Alpha (ann.)": (0.36, 2, "pct"),
    "Beta": (0.857, 3, "num"),
    "t-stat of alpha": (0.770, 3, "num"),
    "Information ratio (regression)": (0.173, 3, "num"),
    "Return difference (ann.)": (-0.31, 2, "pct"),
    "Tracking error (ann.)": (2.27, 2, "pct"),
    "Information ratio (tracking error)": (-0.138, 3, "num"),
    "Breakeven cost (bp)": (16, 0, "num"),
    "MC: median value of $1, strategy": (1.81, 2, "num"),
    "MC: median value of $1, benchmark": (1.86, 2, "num"),
    "MC: 5th percentile, strategy": (1.29, 2, "num"),
    "MC: 5th percentile, benchmark": (1.28, 2, "num"),
    "MC: P(drawdown < -15%), strategy": (21.2, 1, "pct"),
    "MC: P(drawdown < -15%), benchmark": (44.0, 1, "pct"),
    "MC: median worst drawdown, strategy": (-9.6, 1, "pct"),
    "MC: median worst drawdown, benchmark": (-13.3, 1, "pct"),
    "MC: strategy ends ahead": (37, 0, "pct"),
}


def app_values(result, table, breakeven, mc_summary, mc_ahead):
    """The same quantities computed by the app for the official base case."""
    S, B = "Strategy", "Benchmark 40/60"
    t = table
    dd = [k for k in mc_summary.index if k.startswith("Probability of a drawdown")][0]
    return {
        "Reference VIX (1990-2006)": result.vix_ref,
        "Average equity weight held": result.w_held.mean(),
        "Strategy: average return": t.loc["Average return (ann.)", S],
        "Benchmark: average return": t.loc["Average return (ann.)", B],
        "Strategy: CAGR": t.loc["Geometric return (CAGR)", S],
        "Benchmark: CAGR": t.loc["Geometric return (CAGR)", B],
        "Strategy: volatility": t.loc["Volatility (ann.)", S],
        "Benchmark: volatility": t.loc["Volatility (ann.)", B],
        "Strategy: Sharpe ratio": t.loc["Sharpe ratio", S],
        "Benchmark: Sharpe ratio": t.loc["Sharpe ratio", B],
        "Strategy: max drawdown": t.loc["Max drawdown", S],
        "Benchmark: max drawdown": t.loc["Max drawdown", B],
        "Strategy: value of $1": t.loc["Value of $1 at end", S],
        "Benchmark: value of $1": t.loc["Value of $1 at end", B],
        "Alpha (ann.)": t.loc["Alpha (ann.)", S],
        "Beta": t.loc["Beta", S],
        "t-stat of alpha": t.loc["t-stat of alpha", S],
        "Information ratio (regression)": t.loc["Information ratio (regression)", S],
        "Return difference (ann.)": t.loc["Return difference (ann.)", S],
        "Tracking error (ann.)": t.loc["Tracking error (ann.)", S],
        "Information ratio (tracking error)": t.loc["Information ratio (tracking error)", S],
        "Breakeven cost (bp)": breakeven[0] if breakeven else float("nan"),
        "MC: median value of $1, strategy": mc_summary.loc["Median value of $1", S],
        "MC: median value of $1, benchmark": mc_summary.loc["Median value of $1", B],
        "MC: 5th percentile, strategy": mc_summary.loc["5th percentile (bad case)", S],
        "MC: 5th percentile, benchmark": mc_summary.loc["5th percentile (bad case)", B],
        "MC: P(drawdown < -15%), strategy": mc_summary.loc[dd, S],
        "MC: P(drawdown < -15%), benchmark": mc_summary.loc[dd, B],
        "MC: median worst drawdown, strategy": mc_summary.loc["Median worst drawdown", S],
        "MC: median worst drawdown, benchmark": mc_summary.loc["Median worst drawdown", B],
        "MC: strategy ends ahead": mc_ahead,
    }


def compare(app):
    """Rows of (name, notebook text, app text, match). Match = equal at the notebook's display precision."""
    rows = []
    for name, (printed, dec, unit) in PRINTED.items():
        v = app[name]
        shown = round(v * 100, dec) if unit == "pct" else round(v, dec)
        match = abs(shown - printed) < 0.5 * 10 ** (-dec) + 1e-12
        suffix = "%" if unit == "pct" else ""
        rows.append((name, f"{printed:.{dec}f}{suffix}", f"{shown:.{dec}f}{suffix}", match))
    return rows
