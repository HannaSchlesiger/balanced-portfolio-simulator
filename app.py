"""BalanceInvest - interactive companion to the Group AZ notebook (2270 Financial Modeling, Nova SBE).

Run locally:  streamlit run app.py
Financial calculations live in `src/`; pages live in `views/`.
"""
import streamlit as st

from src import config as C
from src.data import DataError
from views import common
from views import (overview, strategy, performance, risk, scenario_lab, robustness_page,
                   monte_carlo, methodology)

st.set_page_config(page_title="BalanceInvest | Volatility-managed 40/60", page_icon=":material/balance:",
                   layout="wide", initial_sidebar_state="expanded")

CSS = """
<style>
  .block-container {padding-top: 4.2rem; max-width: 1280px;}
  h1, h2, h3 {color: #0B1F3A; letter-spacing: -0.01em;}
  h2 {font-size: 1.35rem !important; margin-top: 0.8rem;}
  h3 {font-size: 1.08rem !important;}
  .bi-eyebrow {font-size: .72rem; letter-spacing: .14em; text-transform: uppercase; color: #0F7C7A; font-weight: 600;}
  .bi-title {font-size: 1.85rem !important; margin: .1rem 0 .2rem 0; padding: 0;}
  .bi-sub {color: #475569; font-size: 1.0rem; margin-bottom: .6rem;}
  .bi-badge {display: inline-block; font-size: .78rem; padding: .22rem .7rem; border-radius: 999px; margin-bottom: .8rem;}
  .bi-official {background: #E6F4F3; color: #0B5D5B; border: 1px solid #B9DEDB;}
  .bi-custom {background: #FDF4E3; color: #7A5410; border: 1px solid #EED9AE;}
  .bi-acad {font-size: .68rem; letter-spacing: .12em; color: #5B6FA8; font-weight: 700;}
  .bi-brand {font-size: 1.35rem; font-weight: 700; color: #0B1F3A; margin-bottom: 0;}
  .bi-tag {font-size: .8rem; color: #64748B; margin-top: -.2rem;}
  [data-testid="stMetricValue"] {font-size: 1.45rem; color: #0B1F3A;}
  [data-testid="stMetricLabel"] p {font-size: .82rem; color: #475569;}
  [data-testid="stSidebar"] {background: #F5F7FA;}
  .bi-qa {border-left: 3px solid #0F7C7A; padding: .1rem 0 .1rem .8rem; margin-bottom: .6rem;}
  .bi-qa b {color: #0B1F3A;}
  .bi-step {background: #F5F7FA; border: 1px solid #E5EAF0; border-radius: 10px; padding: .8rem; height: 100%;}
  .bi-step .n {font-size: .7rem; color: #0F7C7A; font-weight: 700; letter-spacing: .1em;}
</style>
"""


def sidebar():
    with st.sidebar:
        st.markdown("<p class='bi-brand'>BalanceInvest</p>"
                    "<p class='bi-tag'>Intelligent allocation. Disciplined risk management.</p>",
                    unsafe_allow_html=True)
        st.divider()
        s = common.scenario()
        if s.is_official():
            st.success("Official academic base case", icon=":material/verified:")
        else:
            st.warning("User-defined scenario active", icon=":material/tune:")
            st.caption(s.describe())
        st.button("Reset to official base case", on_click=common.reset_official, width="stretch",
                  disabled=s.is_official())
        st.toggle("Academic view", key="academic",
                  help="Shows formulas, sample sizes, conventions and the notebook-consistency status. "
                       "Calculations are identical in both views.")
        st.divider()
        st.caption(f"Group {C.GROUP} · {C.COURSE}. Educational project, not investment advice.")


def main():
    st.markdown(CSS, unsafe_allow_html=True)
    common.init_state()
    pages = {
        "Investment": [
            st.Page(overview.render, title="Investment Overview", icon=":material/dashboard:", url_path="overview", default=True),
            st.Page(strategy.render, title="Strategy & Allocation", icon=":material/tune:", url_path="strategy"),
        ],
        "Analytics": [
            st.Page(performance.render, title="Performance Analytics", icon=":material/monitoring:", url_path="performance"),
            st.Page(risk.render, title="Risk & Crisis Analysis", icon=":material/shield:", url_path="risk"),
            st.Page(scenario_lab.render, title="Interactive Scenario Lab", icon=":material/science:", url_path="scenario-lab"),
            st.Page(robustness_page.render, title="Robustness & Costs", icon=":material/fact_check:", url_path="robustness"),
            st.Page(monte_carlo.render, title="Monte Carlo Outlook", icon=":material/stacked_line_chart:", url_path="monte-carlo"),
        ],
        "Transparency": [
            st.Page(methodology.render, title="Methodology & Transparency", icon=":material/menu_book:", url_path="methodology"),
        ],
    }
    nav = st.navigation(pages, position="top")
    try:
        common.market()
    except DataError as exc:
        st.error(f"Historical data could not be loaded: {exc}")
        st.info("No results are shown, because the app never substitutes invented data. "
                "Reload the page in a minute; Yahoo Finance occasionally returns incomplete data.")
        st.stop()
    sidebar()
    nav.run()


main()
