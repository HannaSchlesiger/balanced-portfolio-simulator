# AI disclosure

OpenAI Codex adapted the group's existing v5 notebook calculations into a Streamlit interface. It implemented dataset validation, parameter controls, charts, explanations, tests and deployment preparation. The allocation rule, assets and default assumptions were taken from the group notebook.

Codex fetched the live market data and compared the resulting default sample of 237 monthly returns and the rounded results against the notebook's saved outputs. The comparison included the reference VIX, average equity weight, ending wealth, CAGR, volatility, Sharpe ratio, maximum drawdown, alpha, beta, and both information ratios. Automated tests use synthetic inputs to check signal timing, transaction costs, normalization, regression and drawdown. Student verification has not been recorded.

All 27 repository tests passed. A Streamlit smoke test used live Yahoo Finance and FRED observations and checked the default result, chart rendering, transaction-cost changes and restoration of the notebook defaults.
