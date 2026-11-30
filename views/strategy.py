"""Strategy: thesis, client, assets, the rule, a VIX simulator and the allocation history."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src.portfolio import equity_target
from views import common as U
from views import ui


def render():
    s = U.checked_scenario()
    r = U.run(s)
    ref = r.vix_ref
    ui.page_title("Strategy", "Less equity when expected volatility is high, more when markets are calm — within a fixed mandate.",
                  ui.scenario_chip(s.is_official(), s.describe()))

    # thesis / client / assets
    a, b, c = st.columns(3)
    with a, ui.card("thesis"):
        ui.card_header("Investment thesis")
        st.markdown("Volatility clusters, and expected returns do not rise enough in stormy markets to pay for the extra "
                    "risk. Scaling equity by the inverse of the VIX keeps risk steadier than a static mix. Inspired by "
                    "Moreira & Muir (2017), *Volatility-Managed Portfolios*.")
    with b, ui.card("client"):
        ui.card_header("Target investor")
        st.markdown("US investors close to retirement: long horizon, low tolerance for large losses, holding the "
                    "portfolio in tax-advantaged accounts (IRA, 401(k)), where monthly rebalancing triggers no tax.")
    with c, ui.card("assets"):
        ui.card_header("Underlying assets")
        ui.html("<table class='bi-table'><tbody>"
                "<tr><td><div class='bi-asset'><span class='bi-tk'>SPY</span><div><div class='n'>SPDR S&amp;P 500 ETF</div>"
                "<div class='d'>US large-cap equities · growth</div></div></div></td></tr>"
                "<tr><td><div class='bi-asset'><span class='bi-tk'>IEI</span><div><div class='n'>iShares 3–7 Year Treasury</div>"
                "<div class='d'>Intermediate US Treasuries · ballast</div></div></div></td></tr></tbody></table>")

    # formula + constraints
    a, b = st.columns([1.6, 1])
    with a, ui.card("rule"):
        ui.card_header("Allocation rule", "Set at every month-end; IEI receives the remainder")
        st.latex(r"w^{SPY}_{t}=\operatorname{clip}\!\left(w_{base}\cdot\frac{\overline{VIX}_{1990\text{–}2006}}{VIX_{t}},"
                 r"\;w_{min},\;w_{max}\right)")
        ui.html(f"<div class='bi-mini'><span>Base weight<b>{s.base:.0%}</b></span><span>Reference VIX<b>{ref:.2f}</b></span>"
                f"<span>Minimum<b>{s.w_min:.0%}</b></span><span>Maximum<b>{s.w_max:.0%}</b></span>"
                f"<span>Signal<b>{'Previous-day close' if s.signal == 'previous_day' else C.SIGNALS[s.signal].split(' (')[0]}</b></span></div>")
    with b, ui.card("constraints"):
        ui.card_header("Mandate constraints")
        ui.rows([("Equity range", "set from client preferences, before any backtest", f"{s.w_min:.0%} – {s.w_max:.0%}", None),
                 ("Leverage / short selling", None, "None", None),
                 ("Rebalancing", "both portfolios", "Monthly", None),
                 ("Trading cost", "per unit of value traded", f"{s.cost_bps:g} bp", None)])

    # timeline
    ui.section("Rebalancing timeline")
    ui.html("<div class='bi-steps'>"
            "<div class='bi-step'><div class='n'>01 · OBSERVE</div><div class='t'>Read the VIX</div>"
            "<div class='b'>Close on the trading day before the last trading day of month t.</div></div>"
            "<div class='bi-step'><div class='n'>02 · DECIDE</div><div class='t'>Compute the target</div>"
            "<div class='b'>Apply the rule; IEI gets the rest.</div></div>"
            "<div class='bi-step'><div class='n'>03 · REBALANCE</div><div class='t'>Trade at the close</div>"
            "<div class='b'>From the drifted weights to the target, at the last close of month t.</div></div>"
            "<div class='bi-step'><div class='n'>04 · HOLD</div><div class='t'>Earn month t+1</div>"
            "<div class='b'>New weights only earn next month's return: no look-ahead.</div></div></div>")

    # simulator
    a, b = st.columns([1, 1.7])
    with a, ui.card("sim"):
        ui.card_header("VIX allocation simulator", "Hypothetical level; does not change the backtest")
        vix = st.slider("VIX level", 8.0, 80.0, float(round(ref, 1)), 0.5, key="vix_sim")
        free = s.base * ref / vix
        w = float(equity_target(vix, ref, s.base, s.w_min, s.w_max))
        if free < s.w_min:
            state = f"Minimum binds: {free:.1%} is raised to {s.w_min:.0%}."
        elif free > s.w_max:
            state = f"Maximum binds: {free:.1%} is cut to {s.w_max:.0%}."
        else:
            state = "Within limits: the unclipped weight is used."
        ui.html(f"<div style='display:flex;justify-content:space-between;align-items:baseline'>"
                f"<span class='bi-big'>{w:.1%}</span><span style='font-size:12px;color:{ui.MUTED}'>SPY · "
                f"IEI {1 - w:.1%}</span></div>{ui.bar(w)}")
        ui.rows([("Unclipped weight", None, f"{free:.1%}", None), ("Applied weight", None, f"{w:.1%}", None)])
        st.caption(state)
    with b, ui.card("curve"):
        ui.card_header("VIX and equity exposure", "Target SPY weight for each VIX level")
        grid = np.linspace(8, 80, 400)
        fig = go.Figure()
        fig.add_scatter(x=grid, y=np.clip(s.base * ref / grid, 0, 1.2), name="Unclipped", mode="lines",
                        line=dict(color=CH.LINE2, dash="dot", width=1.4), hovertemplate="%{y:.1%}")
        fig.add_scatter(x=grid, y=equity_target(grid, ref, s.base, s.w_min, s.w_max), name="Target weight",
                        mode="lines", line=dict(color=CH.INK, width=2.2), hovertemplate="%{y:.1%}")
        fig.add_scatter(x=[vix], y=[w], name="Selected", mode="markers",
                        marker=dict(size=9, color=CH.INK, line=dict(color="white", width=2)),
                        hovertemplate="VIX %{x:.1f}: %{y:.1%}<extra></extra>")
        for y, label in [(s.w_min, "min"), (s.w_max, "max"), (s.base, "base")]:
            fig.add_hline(y=y, line=dict(color="#E5E5E5", width=1), annotation_text=f"{label} {y:.0%}",
                          annotation_position="right", annotation_font=dict(size=10.5, color=CH.FAINT))
        fig.add_vline(x=ref, line=dict(color=CH.FAINT, dash="dash", width=1),
                      annotation_text=f"reference {ref:.1f}", annotation_font=dict(size=10.5, color=CH.FAINT))
        CH.layout(fig, None, ".0%", x_title="VIX", height=270, legend=False, hover="closest")
        fig.update_yaxes(range=[0, min(1.05, max(s.w_max + 0.15, 0.7))])
        fig.update_layout(margin=dict(l=4, r=50, t=10, b=4))
        CH.show(fig, "vix_curve")

    # history
    held, free_hist = r.w_held, r.w_free
    ui.kpi_row([
        dict(label="Average equity held", value=f"{held.mean():.1%}", sub=f"Benchmark {C.W_BASE:.0%}"),
        dict(label="Months at the minimum", value=f"{(free_hist <= s.w_min).mean():.1%}",
             sub=f"{int((free_hist <= s.w_min).sum())} of {len(held)} months"),
        dict(label="Months at the maximum", value=f"{(free_hist >= s.w_max).mean():.1%}",
             sub=f"{int((free_hist >= s.w_max).sum())} of {len(held)} months"),
        dict(label="Turnover per year", value=f"{U.ann_turnover(r.turnover[C.STRATEGY]):.0%}",
             sub=f"Benchmark {U.ann_turnover(r.turnover[C.BENCHMARK]):.0%} · two-sided"),
    ])
    with ui.card("hist"):
        ui.card_header("Allocation history", "SPY weight held each month vs the fixed 40% benchmark, with the VIX signal that set it")
        weights = pd.DataFrame({C.STRATEGY: held, C.BENCHMARK: pd.Series(C.W_BASE, index=held.index)})
        fig = CH.lines(weights, None, ".0%", height=230)
        fig.update_traces(line_shape="hv")
        CH.show(fig, "weights_hist")
        sig = r.signal
        fig = go.Figure(go.Scatter(x=sig.index, y=sig, mode="lines", name="VIX signal",
                                   line=dict(color=CH.MUTED, width=1.3), hovertemplate="%{y:.2f}<extra>VIX</extra>"))
        fig.add_hline(y=ref, line=dict(color=CH.FAINT, dash="dash", width=1))
        CH.layout(fig, "VIX", ".0f", height=150, legend=False)
        CH.show(fig, "vix_hist")

    with st.expander("Why these choices? (signal, reference level, limits)"):
        st.markdown(
            "- **VIX** is the market's 30-day volatility forecast for the S&P 500, available at every month-end and "
            "faster than volatility estimated from past monthly returns. It is *not* a forecast of this portfolio's "
            "volatility: the rule changes the equity allocation, and realised portfolio volatility follows from it.\n"
            f"- **Reference VIX = {ref:.2f}**, the 1990–2006 average: known before the sample starts, so no look-ahead.\n"
            "- **Previous-day signal:** VIX closes 15 minutes after the ETFs; using the prior close guarantees the signal "
            "is known before trading.\n"
            "- **Upper limit 60%:** a very low VIX does not mean low risk (lowest VIX close: Nov 2017, months before the "
            "Feb 2018 spike); near-retirees should not exceed a balanced mandate.\n"
            "- **Lower limit 20%:** VIX peaks near market bottoms; keeping some equity limits missed recoveries and trading.")

    U.academic_note(
        r"`w_target[t]` = rule on the signal of month *t*; `w_held[t] = w_target[t-1]` (`shift(1)`); gross "
        r"$R_t = w_t R^{SPY}_t + (1-w_t) R^{IEI}_t$; drifted weight $w^{drift}_t = w_t(1+R^{SPY}_t)/(1+R_t)$; turnover "
        r"$=2|w^{target}_t-w^{drift}_t|$ (two-sided). " + f"Signal in use: *{C.SIGNALS[s.signal]}*.")
