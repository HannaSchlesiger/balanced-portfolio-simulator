"""BalanceInvest - volatility-managed 40/60 portfolio research app (2270 Financial Modeling, Nova SBE).

Run locally:  streamlit run app.py
Financial calculations live in `src/`; pages live in `views/`; the design system is `views/ui.py`.
"""
import streamlit as st

from src.data import DataError
from views import common, nav, ui
from views import (overview, strategy, performance, risk, scenario_lab, monte_carlo, methodology)

st.set_page_config(page_title="BalanceInvest · Portfolio Research", page_icon=":material/insights:",
                   layout="wide", initial_sidebar_state="collapsed")


def main():
    ui.inject()
    common.init_state()
    pages = {
        "overview": st.Page(overview.render, title="Overview", url_path="overview", default=True),
        "strategy": st.Page(strategy.render, title="Strategy", url_path="strategy"),
        "performance": st.Page(performance.render, title="Performance", url_path="performance"),
        "risk": st.Page(risk.render, title="Risk Analytics", url_path="risk"),
        "lab": st.Page(scenario_lab.render, title="Scenario Lab", url_path="scenario-lab"),
        "outlook": st.Page(monte_carlo.render, title="Outlook", url_path="outlook"),
        "methodology": st.Page(methodology.render, title="Methodology", url_path="methodology"),
    }
    current = st.navigation(list(pages.values()), position="hidden")
    current_key = next(k for k, p in pages.items() if p.url_path == current.url_path)
    try:
        common.market()
    except DataError as exc:
        ui.page_title("BalanceInvest")
        st.error(f"Historical data could not be loaded: {exc}")
        st.info("No results are shown, because the app never substitutes invented data. "
                "Reload the page in a minute; Yahoo Finance occasionally returns incomplete data.")
        st.stop()
    nav.header(pages, current_key)
    current.run()


main()
