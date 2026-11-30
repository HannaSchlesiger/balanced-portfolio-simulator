# AI disclosure

OpenAI Codex adapted the group's existing v5 notebook calculations into a Streamlit interface. It implemented dataset validation, parameter controls, charts, explanations, tests and deployment preparation. The allocation rule, assets and default assumptions were taken from the group notebook.

Codex fetched the live market data and compared the resulting default sample of 237 monthly returns and the rounded results against the notebook's saved outputs. The comparison included the reference VIX, average equity weight, ending wealth, CAGR, volatility, Sharpe ratio, maximum drawdown, alpha, beta, and both information ratios. Automated tests use synthetic inputs to check signal timing, transaction costs, normalization, regression and drawdown. Student verification has not been recorded.

All 27 repository tests passed. A Streamlit smoke test used live Yahoo Finance and FRED observations and checked the default result, chart rendering, transaction-cost changes and restoration of the notebook defaults.

## Five-view dashboard update

Codex implemented the hypothetical VIX explorer, parameterized historical simulator, risk charts, stress periods, CSV export and notebook-based block bootstrap. The allocation, lag and cost conventions follow the v5 notebook in the group workspace. The notebook is kept outside the public repository.

A fresh Yahoo Finance and FRED run matched all five rounded reference metrics.

| Metric | Strategy | Fixed 40/60 |
| --- | ---: | ---: |
| Annualized average return | 5.95% | 6.27% |
| CAGR | 5.94% | 6.24% |
| Annualized volatility | 5.86% | 6.38% |
| Sharpe ratio | 0.751 | 0.738 |
| Maximum drawdown | -15.88% | -17.59% |

The paired bootstrap matched the notebook's rounded median ending wealth per dollar (1.81 and 1.86) and rates of drawdowns deeper than 15% (21.2% and 44.0%). No discrepancies appeared at the supplied display precision.

All 30 automated tests passed. A live-data Streamlit smoke test exercised the five views, a base-weight change, fixed benchmark weights, dollar scaling, date selection, invalid weights, reset, the isolated VIX slider, risk chart selections and the bootstrap.

## Interface refinement

Codex refined the five existing views, added VIX preset buttons and budget comparisons, and improved the benchmark cards, navigation, historical stress and bootstrap presentation. A fresh live-data comparison reproduced the five rounded notebook metrics above. The 30 existing automated tests passed. Local browser checks confirmed simulator navigation, default drawdowns, bootstrap probabilities and KPI readability at a narrow viewport. The investment and bootstrap calculations are those in the preceding version.
