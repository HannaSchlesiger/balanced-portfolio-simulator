# BalanceInvest

Interactive companion to the 2270 Financial Modeling group assignment. Explore the group’s volatility-managed SPY/IEI portfolio and compare it with a fixed 40% equity, 60% Treasury benchmark. The sidebar changes transaction costs and equity limits, starting at the notebook’s 10 bps and 20–60% settings.

## Run locally

Use Python 3.12 and run these commands from the repository root.

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project streamlit run app.py
uv run --no-project python -m pytest -q
```

## Methodology and data

The app retrieves monthly dividend- and split-adjusted SPY and IEI closes and daily VIX from Yahoo Finance. The reference VIX averages the 1990–2006 monthly signals. Each signal uses the close one trading day before month-end and determines the following month's equity weight, clamped around a 40% base allocation. Both portfolios rebalance monthly. The notebook's cost method charges both sides of turnover against month-end gross wealth. The 3-month Treasury bill rate is sourced from [FRED TB3MS](https://fred.stlouisfed.org/series/TB3MS) and divided by 1,200 for monthly risk-free returns.

Monthly ETF closes span January 2007 through October 2026. The first return is February 2007. Performance and regression measures follow the v5 notebook. Provider revisions may change historical values. The dashboard explains the strategy’s risks and measurement choices. This educational project does not offer investment advice.

## Source files

- `app.py` contains the Streamlit interface and charts.
- `assignment_model.py` contains market-data loading and the v5 notebook computations.
- `tests/test_assignment_model.py` checks signal timing, turnover costs, benchmark regression and drawdown.
- The `config.py`, `data_loader.py`, `metrics.py` and `portfolio.py` modules and their tests are retained from the earlier prototype. The deployed dashboard uses `assignment_model.py`.

## Streamlit Community Cloud

Select this repository and branch `main` in Streamlit Community Cloud, choose `app.py` as the entry point and select Python 3.12. Dependencies are declared in `requirements.txt`. The data feeds require internet access and no private API key. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

See [AI_DISCLOSURE.md](AI_DISCLOSURE.md) for AI assistance and checks.
