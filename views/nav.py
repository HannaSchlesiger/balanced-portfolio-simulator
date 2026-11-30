"""Two-level header: brand row, then page navigation with sample-period selector and CTA."""
import pandas as pd
import streamlit as st

from views import common as U
from views import ui

NAV = [("overview", "Overview"), ("strategy", "Strategy"), ("performance", "Performance"),
       ("risk", "Risk Analytics"), ("lab", "Scenario Lab"), ("outlook", "Outlook"), ("methodology", "Methodology")]


def header(pages, current_key):
    top_l, top_r, top_t = st.columns([5.6, 2.4, 1.6], vertical_alignment="center")
    top_l.markdown(
        f"<div class='bi-brand'><div class='bi-logo'>{ui.LOGO}</div><span class='bi-word'>BalanceInvest</span>"
        "<span class='bi-sep'>/</span><span class='bi-subbrand'>Portfolio Research</span></div>",
        unsafe_allow_html=True)
    top_r.markdown("<div class='bi-org' style='text-align:right'>Nova SBE · Financial Modeling</div>",
                   unsafe_allow_html=True)
    top_t.toggle("Academic view", key="academic",
                 help="Adds formulas, assumptions, sample sizes and the reproducibility check. "
                      "Both views use identical calculations.")

    with st.container(key="navrow"):
        left, right = st.columns([6, 4], vertical_alignment="center")
        with left:
            with st.container(horizontal=True, gap="medium", vertical_alignment="center", wrap=False, key="navlinks"):
                for key, label in NAV:
                    if key == current_key:
                        st.markdown(f"<span class='bi-nav-active'>{label}</span>", unsafe_allow_html=True)
                    else:
                        st.page_link(pages[key], label=label)
        with right:
            with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small", wrap=False):
                s = U.scenario()
                period = f"{pd.Timestamp(s.start):%b %Y} – {pd.Timestamp(s.end):%b %Y}"
                if current_key == "lab":
                    st.button(period, icon=":material/calendar_today:", disabled=True, key="period_static",
                              help="Set the sample period in the configuration panel below.")
                else:
                    with st.popover(period, icon=":material/calendar_today:"):
                        months = U.sample_months()
                        st.caption("Historical backtest period (return months). Official sample: Feb 2007 – Oct 2026.")
                        st.selectbox("First return month", months, key="sc_start",
                                     format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"))
                        st.selectbox("Last return month", months, key="sc_end",
                                     format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"))
                if current_key != "lab" and st.button("Explore scenario", type="primary", key="cta"):
                    st.switch_page(pages["lab"])
    st.markdown("<div class='bi-rule'></div>", unsafe_allow_html=True)
