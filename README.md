# BalanceInvest

[Open the public dashboard](https://balanceinvest-fm.streamlit.app/)

BalanceInvest is the interactive companion to a 2270 Financial Modeling group assignment. It explores a volatility-managed portfolio for risk-averse U.S. investors with a long horizon, including investors approaching retirement.

## Explore the dashboard

- **Overview** shows benchmark differences, a risk-return summary and a shortcut to the simulator.
- **Strategy Explorer** offers four illustrative VIX presets, a slider and a dollar allocation comparison with fixed 40/60. Historical signals come from the market-data feed.
- **Portfolio Simulator** recalculates the backtest when you change the base stock weight, limits, cost rate, or return window. The investment amount scales dollar values. You can download a CSV with returns, holdings weights, turnover, estimated costs and portfolio values.
- **Risk & Performance Analysis** opens on drawdowns and shows crisis comparisons and hypothetical paired-block bootstrap outcomes below the main chart.
- **Methodology & Transparency** explains the data, formulas and limitations.

## Run locally

Use Python 3.12 and run these commands from the repository root. The dashboard uses Streamlit 1.67 or newer for programmatic tab navigation.

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project streamlit run app.py
uv run --no-project python -m pytest -q
```

## Investment rule and data

SPY supplies U.S. large-cap equity exposure. IEI supplies intermediate-term U.S. Treasury exposure. At month-end, the strategy sets the next month's SPY weight to 40% times reference VIX divided by the current VIX signal, clipped between 20% and 60% by default. The signal uses the close one trading day before month-end. The reference is the mean of the 1990–2006 monthly signals. IEI receives the remaining allocation.

The benchmark stays fixed at 40% SPY and 60% IEI, with the same period and cost rate as the strategy. Both rebalance monthly. The default 10 bps applies to purchases plus sales on pre-trade month-end wealth. The month-end fee reduces the current month's return.

Yahoo Finance provides monthly ETF closing prices in USD adjusted for splits and distributions, plus daily VIX closes. [FRED TB3MS](https://fred.stlouisfed.org/series/TB3MS) provides the 3-month Treasury bill rate used for excess returns. The default sample runs from February 2007 through October 2026. Provider revisions can change historical values.

The hypothetical simulation samples paired 12-month blocks of net returns with replacement and compounds them over 10 years. Historical observations and bootstrap estimates are subject to the assumptions and limitations described in the dashboard. Taxes, inflation adjustments and withdrawals are excluded. The app is educational.

## Source and deployment

`app.py` contains the five Streamlit views. `assignment_model.py` contains the data and reusable notebook-based calculations. The other calculation modules and their tests are retained from the earlier prototype. The group's reference notebook is not tracked in this repository. See [AI_DISCLOSURE.md](AI_DISCLOSURE.md) for the reference comparison and verification.

The live deployment uses Streamlit Community Cloud, branch `main`, and entry point `app.py`. Dependencies are declared in `requirements.txt`. No private API key is required. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
