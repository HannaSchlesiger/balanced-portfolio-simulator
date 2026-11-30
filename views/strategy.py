"""Page 2 - Strategy & Allocation: the mechanism, visually and mathematically."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src.portfolio import equity_target
from views import common as U


def render():
    s = U.checked_scenario()
    r = U.run(s)
    ref = r.vix_ref
    U.page_header("Strategy & Allocation", "How the VIX sets the stock weight, and when the portfolio trades.")
    U.scenario_banner(s)

    st.markdown("## The allocation rule")
    st.latex(r"w^{SPY}_{t} = \operatorname{clip}\!\left(w_{base}\times\frac{\overline{VIX}_{1990\text{–}2006}}"
             r"{VIX_{t}},\; w_{min},\; w_{max}\right), \qquad w^{IEI}_{t} = 1 - w^{SPY}_{t}")
    st.markdown(f"With the current assumptions: $w_{{base}}$ = {s.base:.0%}, $w_{{min}}$ = {s.w_min:.0%}, "
                f"$w_{{max}}$ = {s.w_max:.0%}, and the reference ('normal') VIX = **{ref:.2f}**, the average "
                "monthly signal from 1990 to 2006. Those years are before the sample, so an investor in "
                "January 2007 could have computed the same number. No leverage, no short selling.")

    st.markdown("## Decision timeline")
    steps = [("1 · OBSERVE", "VIX close on the trading day <b>before</b> the last trading day of month <i>t</i>."),
             ("2 · DECIDE", "Compute the target SPY weight with the rule; IEI gets the rest."),
             ("3 · REBALANCE", "Trade at the <b>last close</b> of month <i>t</i>, from the drifted to the target weight."),
             ("4 · HOLD", "Hold these weights through month <i>t+1</i>; they earn next month's return.")]
    for col, (n, txt) in zip(st.columns(4), steps):
        col.markdown(f"<div class='bi-step'><div class='n'>{n}</div>{txt}</div>", unsafe_allow_html=True)
    st.caption("Why the lag? VIX closes 15 minutes after the ETFs. Using the previous day's close guarantees "
               "the signal is known before the trade, and a month-end signal is never applied to returns "
               "earned during that same month.")

    st.markdown("## VIX allocation simulator")
    st.caption("A hypothetical VIX level. This illustrates the rule; it does not change the historical backtest.")
    a, b = st.columns([1, 1.6])
    with a:
        vix = st.slider("Hypothetical VIX level", 8.0, 80.0, float(round(ref, 1)), 0.5)
        free = s.base * ref / vix
        w = float(equity_target(vix, ref, s.base, s.w_min, s.w_max))
        if free < s.w_min:
            state = f"The **minimum** limit binds: the unclipped weight {free:.1%} is raised to {s.w_min:.0%}."
        elif free > s.w_max:
            state = f"The **maximum** limit binds: the unclipped weight {free:.1%} is cut to {s.w_max:.0%}."
        else:
            state = "Neither limit binds: the unclipped weight is used as is."
        m1, m2 = st.columns(2)
        m1.metric("SPY (stocks)", f"{w:.1%}")
        m2.metric("IEI (Treasuries)", f"{1 - w:.1%}")
        fig = go.Figure()
        fig.add_bar(y=[""], x=[w], orientation="h", name="SPY", marker_color=CH.TEAL,
                    hovertemplate="SPY %{x:.1%}<extra></extra>")
        fig.add_bar(y=[""], x=[1 - w], orientation="h", name="IEI", marker_color="#C9D3DF",
                    hovertemplate="IEI %{x:.1%}<extra></extra>")
        fig.update_layout(barmode="stack")
        CH.layout(fig, None, None, height=120, hover="closest")
        fig.update_xaxes(tickformat=".0%", range=[0, 1])
        fig.update_layout(margin=dict(l=4, r=4, t=30, b=4))
        CH.show(fig, "alloc_bar")
        st.markdown(f"Unclipped weight: **{free:.1%}** → applied weight: **{w:.1%}**. {state}")
    with b:
        grid = np.linspace(8, 80, 400)
        fig = go.Figure()
        fig.add_scatter(x=grid, y=np.clip(s.base * ref / grid, 0, 1.2), name="Unclipped rule", mode="lines",
                        line=dict(color=CH.GREY, dash="dot", width=1.5), hovertemplate="%{y:.1%}")
        fig.add_scatter(x=grid, y=equity_target(grid, ref, s.base, s.w_min, s.w_max), name="Target SPY weight",
                        mode="lines", line=dict(color=CH.TEAL, width=2.6), hovertemplate="%{y:.1%}")
        fig.add_scatter(x=[vix], y=[w], name="Your VIX", mode="markers",
                        marker=dict(size=11, color=CH.NAVY, line=dict(color="white", width=2)),
                        hovertemplate="VIX %{x:.1f}: %{y:.1%}<extra></extra>")
        for y, label in [(s.w_min, f"min {s.w_min:.0%}"), (s.w_max, f"max {s.w_max:.0%}"),
                         (s.base, f"base {s.base:.0%}")]:
            fig.add_hline(y=y, line=dict(color="#CBD5E1", dash="dash", width=1),
                          annotation_text=label, annotation_position="top right",
                          annotation_font_color=CH.SLATE)
        fig.add_vline(x=ref, line=dict(color=CH.GOLD, dash="dash", width=1),
                      annotation_text=f"reference VIX {ref:.2f}", annotation_font_color=CH.SLATE)
        CH.layout(fig, "SPY weight", ".0%", x_title="VIX level", height=360)
        fig.update_yaxes(range=[0, min(1.05, max(s.w_max + 0.15, 0.7))])
        CH.show(fig, "vix_curve")

    st.markdown("## Allocation history")
    held, free_hist = r.w_held, r.w_free
    k = st.columns(4)
    U.kpi(k[0], "Average SPY weight held", f"{held.mean():.1%}", f"Benchmark: {C.W_BASE:.0%}")
    U.kpi(k[1], "Months at the minimum", f"{(free_hist <= s.w_min).mean():.1%}", f"{int((free_hist <= s.w_min).sum())} months at {s.w_min:.0%}")
    U.kpi(k[2], "Months at the maximum", f"{(free_hist >= s.w_max).mean():.1%}", f"{int((free_hist >= s.w_max).sum())} months at {s.w_max:.0%}")
    U.kpi(k[3], "Turnover p.a. (two-sided)", f"{U.ann_turnover(r.turnover[C.STRATEGY]):.0%}",
          f"Benchmark: {U.ann_turnover(r.turnover[C.BENCHMARK]):.0%} of portfolio value")

    weights = pd.DataFrame({C.STRATEGY: held, C.BENCHMARK: pd.Series(C.W_BASE, index=held.index)})
    fig = CH.lines(weights, "SPY weight held during the month", ".0%", height=320)
    fig.update_traces(line_shape="hv")
    CH.show(fig, "weights_hist")
    sig = r.signal.rename("VIX signal")
    fig = go.Figure()
    fig.add_scatter(x=sig.index, y=sig, name="VIX signal that set the month's weight", mode="lines",
                    line=dict(color=CH.SLATE, width=1.6), hovertemplate="%{y:.2f}")
    fig.add_hline(y=ref, line=dict(color=CH.GOLD, dash="dash", width=1), annotation_text=f"reference {ref:.2f}",
                  annotation_font_color=CH.SLATE)
    CH.layout(fig, "VIX", ".0f", height=260)
    CH.show(fig, "vix_hist")
    st.caption("The VIX shown for month *t+1* is the signal observed at the end of month *t*. "
               "VIX is the market's 30-day volatility forecast for the S&P 500, not a forecast of this portfolio's "
               "volatility: the rule changes the *equity allocation*; realised portfolio volatility follows from it.")

    U.academic_note(
        "**Weights in the code.** `w_target[t]` = rule applied to the signal of month *t*; "
        "`w_held[t] = w_target[t-1]` (`shift(1)`); gross return $R_t = w^{held}_t R^{SPY}_t + (1-w^{held}_t) R^{IEI}_t$; "
        "drifted weight $w^{drift}_t = w^{held}_t(1+R^{SPY}_t)/(1+R_t)$; turnover $= 2|w^{target}_t - w^{drift}_t|$ "
        "(two-sided: value sold + value bought). "
        f"Signal timing in use: *{C.SIGNALS[s.signal]}*.")
