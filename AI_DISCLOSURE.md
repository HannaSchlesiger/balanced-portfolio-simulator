# AI disclosure

OpenAI Codex assisted with the initial BalanceInvest implementation for a university Financial Modeling assignment. It generated the Streamlit dashboard, Plotly charts, Yahoo Finance data loader, portfolio and metrics modules, configuration, automated tests and documentation.

The numerical tests use synthetic prices and returns with independently specified expected results. They cover holdings drift, calendar-based rebalancing, trade fees, data gaps, benchmark equivalence, cumulative returns, drawdown, alpha and beta. Synthetic fixtures are for verification only.

The student group should review and approve the provisional ETFs, data snapshot, risk-free rate, trade timing, fee treatment and benchmark definitions. The group should reconcile the output against its final notebook and investor prospectus and review its course’s AI disclosure requirements. Student verification has not been recorded.

Codex ran all 24 automated tests successfully under Python 3.12. A Streamlit smoke test loaded the default live Yahoo Finance sample, rendered 11 metrics and eight charts, changed the equity allocation to 80%, and verified that reset restored 60%. The local browser displayed the shared sample of 2,766 closes from January 2, 2015 through December 31, 2025.
