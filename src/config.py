"""Official assumptions of the group's v5 notebook (Section 1) and app-wide labels.

Every number here is copied from `FM_group_assignment_backtest_v5.ipynb`. Change them only
together with the notebook, otherwise the app stops reproducing the submitted results.
"""

# A1 - sample period. yfinance treats `end` as exclusive: last monthly price is October 2026
START = "2007-01-01"          # IEI launched in January 2007 -> first return February 2007
END = "2026-11-01"

# A5/A6 - allocation rule
W_BASE = 0.40                 # benchmark equity weight and strategy weight at a "normal" VIX
W_MIN = 0.20                  # lowest equity weight (client mandate)
W_MAX = 0.60                  # highest equity weight (client mandate)
VIX_REF_START, VIX_REF_END = "1990-01-01", "2006-12-31"

# A9 - trading cost per unit of value traded (10 bp)
COST_BPS = 10

# A12 - longer-history check (notebook Section 6.2)
LONG_START = "1993-12-01"     # first return: January 1994
LONG_BOND = "VFITX"           # Vanguard Intermediate-Term Treasury Fund, stand-in for IEI

# rolling window (notebook Section 5.5)
ROLL = 36

# A11 - Monte Carlo
N_SIM = 10_000
N_MONTHS = 120
BLOCK = 12
SEED = 2270

# cost levels of the notebook's sensitivity table (Section 6), in basis points
COST_GRID_BPS = (0, 5, 10, 25, 50)

# tickers and display names (names follow the notebook's tables)
EQUITY, BOND, VIX_TICKER = "SPY", "IEI", "^VIX"
STRATEGY, BENCHMARK, MARKET = "Strategy", "Benchmark 40/60", "SPY"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=TB3MS"

# signal timing variants (notebook Section 6.1). "previous_day" is the official rule (A7)
SIGNALS = {
    "previous_day": "VIX close one trading day before month-end (official)",
    "same_day": "Same-day month-end VIX close (slightly optimistic)",
    "one_month_delay": "VIX signal one month older (pessimistic)",
}

# project identification (copied from the notebook header and README)
COURSE = "2270 Financial Modeling · Nova School of Business and Economics"
GROUP = "AZ"
MEMBERS = ("Marie-Christin Pelz", "Hanna Amelie Schlesiger", "Youssef Filali",
           "Mohamed Imad Boukhsibi", "Bérénice Jedersberger", "Denis Kurtanovic")
APP_URL = "https://balanceinvest-fm.streamlit.app/"
REPO_URL = "https://github.com/HannaSchlesiger/balanced-portfolio-simulator"
