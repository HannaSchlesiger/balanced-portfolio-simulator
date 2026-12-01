# BalanceInvest — a volatility-managed 40/60 portfolio

*Intelligent allocation. Disciplined risk management.*

Interactive companion to the **2270 Financial Modeling group assignment (Nova SBE), Group AZ**:
Marie-Christin Pelz, Hanna Amelie Schlesiger, Youssef Filali, Mohamed Imad Boukhsibi, Bérénice Jedersberger,
Denis Kurtanovic.

- **Live app:** https://balanceinvest-fm.streamlit.app/
- **Source code:** https://github.com/HannaSchlesiger/balanced-portfolio-simulator

All calculations reproduce the group's submitted backtest. Educational project; not investment advice.

## The strategy

- **Assets:** SPY (S&P 500) and IEI (3–7 year US Treasuries), USD. No leverage, no short selling.
- **Rule:** at each month-end, SPY weight = clip(40% × VIX_ref / VIX_signal, 20%, 60%); IEI gets the rest.
  VIX_signal = VIX close on the trading day *before* the last trading day of the month;
  VIX_ref = mean monthly signal 1990–2006 (before the sample). Trade at the last close; hold during the next month.
- **Benchmark:** fixed 40% SPY / 60% IEI, rebalanced monthly, same costs.
- **Costs:** 10 bp × value traded (two-sided turnover), `R_net = R − c · TO · (1 + R)`, charged in the month of the trade.
- **Sample:** first return Feb 2007, last Oct 2026 (237 months). Monthly simple returns from adjusted prices
  (`auto_adjust=True`); risk-free rate FRED TB3MS / 100 / 12.

## The app

| Page | What it shows |
|---|---|
| Overview | Five KPIs vs the benchmark, performance chart (growth of $1 or USD, linear/log), holdings with the latest target weights, allocation, risk dashboard, generated insights, drawdown history, crisis years |
| Strategy | Thesis, benchmark, assets, the rule, constraints, rebalancing timeline, VIX allocation simulator, allocation and VIX history |
| Performance | All required measures (avg. return, volatility, Sharpe, alpha, beta, IR) plus CAGR, MDD, TE, both IRs and the alpha t-stat, each interpreted; calendar years; relative wealth; rolling 36-month measures |
| Risk Analytics | Drawdowns, deepest episodes, crisis years, stress windows, a **crisis explorer** (pick 2008, 2020, 2022 or a stress window), intramonth drawdowns; second tab: cost sensitivity and breakeven, signal timing, 0–100% limits, fixed-mix diagnostic, limits grid, 1994–2026 VFITX check |
| Scenario Lab | Investment amount, base/min/max equity, costs, sample period, VIX signal timing (previous day, same day, one month old), presets, matched static benchmark; results vs the official rule and the 40/60 benchmark; CSV/JSON exports |
| Outlook | 10,000-path paired 12-month block bootstrap (seed 2270) with adjustable horizon and amount: fan chart, end-value and drawdown distributions |
| Methodology | Data, formulas, safeguards, limitations and a live reproducibility check |

An **Academic view** toggle in the header adds formulas, sample sizes and conventions; calculations are identical.

## Run locally

Python 3.12 recommended.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tests (the two `network` tests download live data and compare with the reference results):

```bash
pip install -r requirements-dev.txt
pytest                    # all tests
pytest -m "not network"   # offline only
```

If downloads fail behind a TLS-inspecting network (e.g. a university proxy), point `SSL_CERT_FILE`,
`REQUESTS_CA_BUNDLE` and `CURL_CA_BUNDLE` at a CA bundle that includes your network's root certificate.

## Code structure

```
app.py                  page registry and navigation
src/                    calculation engine (no Streamlit code except charts.py)
  config.py             official parameters of the backtest
  data.py               Yahoo Finance / FRED downloads and validation
  portfolio.py          allocation rule, backtest, costs, daily wealth
  metrics.py            performance measures, drawdowns, rolling statistics
  robustness.py         cost sensitivity, breakeven, timing, limits, fixed mix, long history
  simulation.py         paired block bootstrap
  interpretations.py    deterministic, data-driven explanations
  reference.py          reported reference results (used only for the reproducibility check)
  charts.py             Plotly styling
views/                  one module per page; ui.py = design system (tokens, CSS, cards, tables), nav.py = header
tests/                  engine vs reference implementation, look-ahead, costs, metrics, simulation
```

## Reproducibility

`tests/reference_transcript.py` contains the backtest's calculation code verbatim. The tests run it and the app
engine on identical inputs and require equality to 1e-12 (weights, returns, turnover, every table value,
breakeven, robustness table, bootstrap paths). Live tests check the app on today's data against the reported
reference results (reported precision) and against a full-precision reference run saved on 2026-11-30
(`tests/fixtures/`; tolerance 1e-5 because Yahoo's adjusted prices vary by about 1e-6 between downloads).

## Deployment (Streamlit Community Cloud)

Repository `HannaSchlesiger/balanced-portfolio-simulator`, branch `main`, entry point `app.py`, dependencies
from `requirements.txt`. No secrets or API keys are needed. After pushing to `main`, the app redeploys automatically;
check the live URL afterwards.

## Limitations

Two US assets only; Treasuries do not protect when stocks and bonds fall together (2022); the strategy can miss
rebounds; ~20 years of data with few crises; the alpha is not statistically significant; survivorship and
hindsight bias; nominal returns before taxes; the bootstrap only reuses
2007–2026 history. Provider data revisions can change historical values slightly.
