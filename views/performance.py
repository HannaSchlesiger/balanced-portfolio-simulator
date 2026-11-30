"""Page 3 - Performance Analytics: the assignment's required measures, each interpreted."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import metrics as M
from views import common as U

ORDER = ["Average return (ann.)", "Geometric return (CAGR)", "Volatility (ann.)", "Sharpe ratio",
         "Max drawdown", "Value of $1 at end", "Alpha (ann.)", "Beta", "t-stat of alpha",
         "Information ratio (tracking error)", "Return difference (ann.)", "Tracking error (ann.)",
         "Information ratio (regression)"]
REQUIRED = {"Average return (ann.)", "Volatility (ann.)", "Sharpe ratio", "Alpha (ann.)", "Beta",
            "Information ratio (tracking error)"}


def render():
    s = U.checked_scenario()
    matched = st.session_state.sc_matched and abs(s.base - C.W_BASE) > 1e-12
    r = U.run(s, matched=matched)
    t = U.perf_table(s, matched=matched)
    U.page_header("Performance Analytics", "Every measure the assignment requires, with what it means for the client.")
    U.scenario_banner(s)

    st.markdown("## Cumulative wealth")
    c = st.columns([1, 1, 3])
    log = c[0].toggle("Log scale", key="perf_log")
    spy = c[1].toggle("Add SPY", key="perf_spy")
    cols = [x for x in r.returns.columns if x != C.MARKET] + ([C.MARKET] if spy else [])
    CH.lines(r.wealth[cols], "Value of $1 invested", ".2f", key="perf_wealth", log=log)

    st.markdown("## Performance table")
    st.caption("Monthly data, net of trading costs. ★ = measure required by the assignment. Relative measures are "
               "against the 40/60 benchmark. N/A = not applicable or undefined (never shown as zero).")
    view = t.reindex(ORDER)
    shown = M.fmt_table(view)
    shown.loc["Alpha (ann.)", C.BENCHMARK] = "0.00% (def.)"
    shown.loc["Beta", C.BENCHMARK] = "1.000 (def.)"
    shown.index = [("★ " if k in REQUIRED else "") + k for k in shown.index]
    shown["Interpretation"] = [I.metric_reading(k, t) for k in ORDER]
    st.dataframe(shown, width="stretch", height=500,
                 column_config={"Interpretation": st.column_config.TextColumn(width="large")})
    st.markdown(f"**Bottom line.** {I.vs_benchmark_sentence(t)}")
    st.download_button("Download performance table (CSV)", view.to_csv(index_label="Measure"),
                       "balanceinvest_performance.csv", "text/csv")

    with st.expander("Two information ratios — why they can have different signs"):
        st.markdown(
            "- **Tracking-error IR (headline, formula sheet):** "
            r"$IR = \dfrac{12\,\overline{(R-R^b)}}{\sqrt{12}\,\sigma(R-R^b)}$ — did the strategy beat the benchmark in raw returns?" "\n"
            "- **Regression IR:** "
            r"$IR = \dfrac{12\,\alpha}{\sqrt{12}\,\sigma(\varepsilon)}$ — after adjusting for the lower beta, is anything left?" "\n\n"
            "A beta below 1 means the strategy is *expected* to earn less than the benchmark when the benchmark rises. "
            "If it loses less than that, alpha is positive even though the raw return difference is negative. "
            f"Here: tracking-error IR {U.num(t.loc['Information ratio (tracking error)', C.STRATEGY])}, "
            f"regression IR {U.num(t.loc['Information ratio (regression)', C.STRATEGY])}, "
            f"alpha t-statistic {U.num(t.loc['t-stat of alpha', C.STRATEGY], 2)}. "
            "The t-statistic is approximate: α / (σ(ε)/√T), ignoring the estimation error of beta.")

    with st.expander("Context: regression against the stock market (SPY)"):
        vs = pd.DataFrame({n: M.alpha_beta_ir(r.returns[n], r.returns[C.MARKET], r.rf)
                           for n in (C.STRATEGY, C.BENCHMARK)})
        st.dataframe(M.fmt_table(vs), width="stretch")
        st.caption("Same regression as above with SPY as the explanatory portfolio (notebook Section 5.2). "
                   "Beta here shows how much stock-market exposure each conservative portfolio carries.")

    st.markdown("## Calendar-year returns")
    yearly = M.calendar_returns(r.returns[[C.STRATEGY, C.BENCHMARK]])
    months = yearly.pop("Months")
    labels = [f"{y}*" if m < 12 else str(y) for y, m in months.items()]
    CH.bars(yearly.set_axis(labels), "Return", ".1%", key="perf_years", height=360)
    partial = [f"{y} ({m} months)" for y, m in months.items() if m < 12]
    if partial:
        st.caption("* Partial calendar year: " + ", ".join(partial) + ". Returns compound only the months in the sample.")

    st.markdown(f"## Rolling {C.ROLL}-month measures")
    if len(r.returns) < C.ROLL + 1:
        st.info(f"Select at least {C.ROLL + 1} months to see rolling measures.")
    else:
        roll = M.rolling(r.returns[[C.STRATEGY, C.BENCHMARK]], r.rf)
        tab = st.tabs(["Sharpe ratio", "Volatility", "Beta vs benchmark", "Active return"])
        with tab[0]:
            CH.lines(roll["sharpe"].dropna(), f"{C.ROLL}-month Sharpe ratio", ".2f", key="roll_sh", height=320)
            sh = roll["sharpe"].dropna()
            share = (sh[C.STRATEGY] > sh[C.BENCHMARK]).mean()
            st.caption(f"The strategy has the higher Sharpe ratio in {share:.0%} of {len(sh)} overlapping windows, "
                       f"but only {len(r.returns) // C.ROLL} windows are non-overlapping. Read this as *which kinds of "
                       "periods* favoured the strategy, not as a probability.")
        with tab[1]:
            CH.lines(roll["vol"].dropna(), "Annualized volatility", ".1%", key="roll_vol", height=320)
        with tab[2]:
            b = roll["beta"].dropna().rename("Strategy beta vs 40/60")
            fig = go.Figure(go.Scatter(x=b.index, y=b, mode="lines", line=dict(color=CH.TEAL, width=2.2),
                                       name=b.name, hovertemplate="%{y:.2f}"))
            fig.add_hline(y=1, line=dict(color=CH.GREY, dash="dash", width=1))
            CH.layout(fig, "Beta", ".2f", height=320)
            CH.show(fig, "roll_beta")
            st.caption("Below 1 in stormy periods (less equity than the benchmark), above 1 in long calm periods.")
        with tab[3]:
            a = roll["active"].dropna()
            fig = go.Figure(go.Scatter(x=a.index, y=a, mode="lines", fill="tozeroy", name="Active return",
                                       line=dict(color=CH.TEAL, width=1.8), fillcolor="rgba(15,124,122,0.12)",
                                       hovertemplate="%{y:.2%}"))
            CH.layout(fig, "Strategy − benchmark, p.a.", ".1%", height=320)
            CH.show(fig, "roll_active")

    st.markdown("## Relative performance")
    rel = (r.wealth[C.STRATEGY] / r.wealth[C.BENCHMARK]).rename("Strategy ÷ benchmark wealth")
    fig = go.Figure(go.Scatter(x=rel.index, y=rel, mode="lines", line=dict(color=CH.TEAL, width=2.2),
                               name=rel.name, hovertemplate="%{y:.3f}"))
    fig.add_hline(y=1, line=dict(color=CH.GREY, dash="dash", width=1))
    CH.layout(fig, "Relative wealth", ".2f", height=300)
    CH.show(fig, "relative")
    st.caption("Rising = strategy ahead of the benchmark since the start; falling = lagging.")

    U.academic_note(
        r"Annualized return $=12\bar R$; CAGR $=\left(\prod(1+R_t)\right)^{12/T}-1$; volatility $=\sqrt{12}\,\sigma(R)$; "
        r"Sharpe $=\dfrac{12\,\overline{R-R^f}}{\sqrt{12}\,\sigma(R-R^f)}$; regression "
        r"$R_t-R^f_t=\alpha+\beta(R^b_t-R^f_t)+\varepsilon_t$ with $\beta=\operatorname{cov}/\operatorname{var}$ (sample, ddof = 1). "
        f"T = {len(r.returns)}; R^f = FRED TB3MS / 100 / 12.")
