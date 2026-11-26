# BalanceInvest

**Interactive Portfolio & Risk Analysis**

BalanceInvest is a university Financial Modeling dashboard for exploring how equity and bond allocations affected historical portfolio returns and risk. The initial setting is 60% global equities and 40% U.S. investment-grade bonds, with long-term capital appreciation and lower downside exposure than an all-equity strategy as its objective. The dashboard is for education and does not provide personalized financial advice.

## Run locally

Use Python 3.12. From the project folder, run:

```bash
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-project streamlit run app.py
```

To run the tests from this folder:

```bash
uv run --no-project python -m pytest -q
```

The same dependency file supports standard Python environments using `pip install -r requirements.txt` followed by `streamlit run app.py`.

## Files

| Path | Purpose |
| --- | --- |
| `app.py` | Streamlit controls, five dashboard tabs and Plotly charts |
| `config.py` | ETF metadata, default inputs and provisional financial assumptions |
| `data_loader.py` | Yahoo Finance adjusted-close retrieval and date alignment |
| `portfolio.py` | Holdings, scheduled trades, cash fees and daily returns |
| `metrics.py` | Historical return and risk calculations |
| `tests/` | Synthetic analytical and regression checks |
| `.streamlit/config.toml` | Dashboard theme |
| `requirements.txt` | Local and Community Cloud dependencies |
| `AI_DISCLOSURE.md` | AI assistance, validation and student review items |

## What the dashboard does

Adjust allocation, initial investment, date range, rebalancing frequency and transaction fee rate from the sidebar. Compare normalized growth with the pure equity and bond benchmarks, inspect drawdowns and rolling volatility, and compare seven strategies on the same effective sample. The Strategy Comparison tab highlights the original 60/40 mix.

## Provisional methodology

The initial sample is January 2015 through December 2025, subject to shared coverage. The provisional funds are Vanguard Total World Stock ETF and Vanguard Total Bond Market ETF, priced in USD. The loader uses daily closes adjusted for splits and distributions from [Yahoo Finance via yfinance](https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html). It trims unavailable edge dates and stops on a reported gap inside shared coverage. No missing price is fabricated.

Holdings start at the first shared close. Monthly, quarterly and annual strategies rebalance at the first shared close of each new period, after old holdings receive the closing return. Buy and Hold makes no scheduled trades. Fees are charged on purchases plus sales. Post-fee wealth is allocated to the exact target. Initial funding carries no fee and final wealth is marked to market without liquidation.

Daily means and sample volatility use 252 observations per year for arithmetic annualization. CAGR uses actual elapsed time with 365.25 days per year. The provisional risk-free rate is a constant 2% effective annually, compounded down to a daily rate. The equity-only benchmark supplies the return series for Jensen’s alpha, beta and information ratio. See the app’s methodology tab for formulas.

Backtests depend on today’s selected ETFs and a revisable data feed. Missing sessions in both feeds are difficult to identify, and the model assumes fractional holdings and execution at close. It excludes taxes, inflation adjustments, currency conversion and trading frictions beyond the entered proportional fee. Market, rate, credit and currency risk remain, and diversification does not guarantee capital protection.

## Change the ETFs or assumptions

Edit the two ticker and fund name pairs in `config.py`. Use funds quoted in the configured currency and update the ETF descriptions if their exposures change. Review the date defaults, risk-free rate and the README’s provisional asset descriptions with the group before final submission.

## Reuse the calculations in Colab

Upload `config.py`, `data_loader.py`, `portfolio.py` and `metrics.py` into the same Colab working folder. Ensure NumPy, pandas and yfinance are available in the notebook environment. Run this cell to obtain the same default backtest and statistics:

```python
import config as cfg
import metrics
from data_loader import load_prices
from portfolio import backtest, daily_returns

prices = load_prices(cfg.TICKERS, cfg.DEFAULT_START, cfg.DEFAULT_END)
equity = cfg.DEFAULT_EQUITY_PERCENT / 100
result = backtest(prices, (equity, 1 - equity), cfg.DEFAULT_INVESTMENT,
                  cfg.DEFAULT_REBALANCING, cfg.DEFAULT_COST_BPS)
returns = daily_returns(result.values)
print(metrics.cagr(result.values), metrics.sharpe_ratio(returns))
```

Save the exact aligned price snapshot, effective dates, assumptions and dependency versions used for the final submission. Use that snapshot and the same function calls in the dashboard and notebook validation, then reconcile the outputs with the investor prospectus.

## Deploy when authorized

Put the contents of this folder at the root of a GitHub repository, including the hidden `.streamlit` folder. In Streamlit Community Cloud, choose **Create app**, select the GitHub repository and branch, set the entry point to `app.py`, and choose Python 3.12 in advanced settings. Community Cloud installs `requirements.txt`. No API key is required. [Streamlit Community Cloud deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
