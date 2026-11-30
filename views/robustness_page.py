"""Robustness and transaction costs (shown as a tab of Risk Analytics)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import metrics as M
from src.data import DataError
from src.portfolio import wealth_path
from views import common as U
from views import ui

S, B = C.STRATEGY, C.BENCHMARK


def render_body(s):
    cost_tab, be, timing, held, w_avg, fixed_tab = U.robustness(**s.as_dict())
    r = U.run(s)

    # ---------------------------------------------------------------- costs
    a, b = st.columns([1.15, 1])
    with a, ui.card("costs"):
        ui.card_header("Transaction cost sensitivity", "Same gross returns and turnover, different cost rates")
        view = pd.DataFrame({
            "Sharpe": [f"{x:.3f} <span class='m'>/ {y:.3f}</span>" for x, y in zip(cost_tab["Sharpe strategy"], cost_tab["Sharpe benchmark"])],
            "CAGR": [f"{x:.2%} <span class='m'>/ {y:.2%}</span>" for x, y in zip(cost_tab["CAGR strategy"], cost_tab["CAGR benchmark"])],
            "CAGR difference": [ui.signed(x, ui.pp(x)) for x in cost_tab["CAGR difference"]],
            "Cost drag p.a.": [f"{x:.2%} <span class='m'>/ {y:.2%}</span>" for x, y in
                               zip(cost_tab["Annual cost drag strategy"], cost_tab["Annual cost drag benchmark"])],
        }, index=[f"{bp} bp" + (" · base" if abs(bp - s.cost_bps) < 1e-9 else "") for bp in cost_tab.index])
        ui.table(view, first_label="Cost per unit traded")
        st.caption(f"Strategy / benchmark. Turnover is independent of the cost rate: {12 * r.turnover[S].mean():.0%} vs "
                   f"{12 * r.turnover[B].mean():.0%} of portfolio value per year (two-sided). Measured spreads for these "
                   "ETFs are well under 1 bp; 10 bp is deliberately conservative; 50 bp is a single-stock retail figure.")
    with b, ui.card("breakeven"):
        ui.card_header("Breakeven cost", "Where the Sharpe-ratio advantage disappears")
        fig = go.Figure()
        for col, n in [("Sharpe strategy", S), ("Sharpe benchmark", B)]:
            fig.add_scatter(x=cost_tab.index, y=cost_tab[col], name=n, mode="lines+markers",
                            line=dict(color=CH.color(n), width=1.9, dash=CH.dash(n)), marker=dict(size=6),
                            hovertemplate="%{y:.3f}<extra>" + n + "</extra>")
        if be is not None and be[0] != "already_below":
            fig.add_vline(x=be[0], line=dict(color=CH.NEG, dash="dot", width=1),
                          annotation_text=f"{be[0]} bp", annotation_font=dict(size=11, color=CH.NEG))
        CH.layout(fig, None, ".3f", x_title="bp per unit traded", height=230)
        CH.show(fig, "cost_sharpe")
        ui.html(f"<div class='bi-disc'>{I.breakeven_sentence(be, s.cost_bps)}</div>")

    # ---------------------------------------------------------------- timing and limits
    with ui.card("timing"):
        ui.card_header("Signal timing and equity limits", "Identical backtest, only the signal or the limits change")
        keys = ["Average return (ann.)", "Geometric return (CAGR)", "Volatility (ann.)", "Sharpe ratio", "Max drawdown",
                "Value of $1 at end"]
        tv = pd.DataFrame({k: [M.fmt_value(k, timing.loc[n, k]) for n in timing.index] for k in keys}, index=timing.index)
        tv.columns = ["Avg. return", "CAGR", "Volatility", "Sharpe", "Max DD", "$1 →"]
        tv.index = [n.replace("Main rule (VIX day before month-end)", "Main rule · previous-day VIX")
                    .replace("Same-day month-end VIX", "Same-day VIX · potentially optimistic")
                    .replace("VIX one month older", "One-month-old VIX · pessimistic") for n in tv.index]
        ui.table(tv, first_label="Variant", highlight={tv.index[0]})
        same, late = timing.loc["Same-day month-end VIX"], timing.loc["VIX one month older"]
        free, bench = timing.loc["No limits on equity weight (0-100%)"], timing.loc["Benchmark 40/60"]
        w_free = held["No limits on equity weight (0-100%)"]
        st.caption(
            f"Same-day VIX (Sharpe {same['Sharpe ratio']:.3f}) is not fully known when the ETFs close, so it is optimistic. "
            f"With a one-month-old VIX the Sharpe ratio is {late['Sharpe ratio']:.3f} vs {bench['Sharpe ratio']:.3f} for the "
            f"benchmark: the rule needs to react quickly. Without limits the weight would range from {w_free.min():.0%} "
            f"({w_free.idxmin():%b %Y}) to {w_free.max():.0%} ({w_free.idxmax():%b %Y}), outside a near-retiree's mandate.")

    # ---------------------------------------------------------------- fixed mix + grid
    a, b = st.columns(2)
    with a, ui.card("fixed"):
        fx = fixed_tab.columns[1]
        ui.card_header("Is it just more equity?", f"Static mix at the strategy's realised average weight ({w_avg:.1%} SPY)")
        sub = fixed_tab.loc[["Geometric return (CAGR)", "Volatility (ann.)", "Sharpe ratio", "Max drawdown"]]
        ui.table(M.fmt_table(sub).rename(columns={fx: "Fixed mix"}), first_label="")
        more_vol = fixed_tab.loc["Volatility (ann.)", fx] > fixed_tab.loc["Volatility (ann.)", S]
        st.caption(("With the same average exposure the static mix was more volatile, so the lower risk comes from when "
                    "equity is held, not how much. " if more_vol else
                    "The static mix was not more volatile, so this sample shows no timing benefit. ")
                   + "The average is known only after the backtest: a diagnostic, not an investable alternative.")
    with b, ui.card("grid"):
        ui.card_header("Sensitivity to the equity limits", "A transparent grid, not an optimisation — no cell is recommended")
        metric = st.segmented_control("Metric", ["Sharpe ratio", "Max drawdown"], default="Sharpe ratio",
                                      key="grid_metric", label_visibility="collapsed") or "Sharpe ratio"
        sharpe, mdd, bench_p = U.grid(**s.as_dict())
        z = sharpe if metric == "Sharpe ratio" else mdd
        fmt = ".3f" if metric == "Sharpe ratio" else ".1%"
        text = z.map(lambda v: "" if pd.isna(v) else format(v, fmt))
        fig = go.Figure(go.Heatmap(z=z.values, x=[f"max {c}" for c in z.columns], y=[f"min {i}" for i in z.index],
                                   text=text.values, texttemplate="%{text}", textfont=dict(size=11, color=CH.INK),
                                   colorscale=[[0, "#FAFAFA"], [1, "#BDBDBD"]], showscale=False, xgap=3, ygap=3,
                                   hovertemplate="%{y}, %{x}: %{z:" + fmt + "}<extra></extra>"))
        CH.layout(fig, None, None, height=210, legend=False, hover="closest")
        CH.show(fig, "bounds_grid")
        ref = bench_p["Sharpe ratio"] if metric == "Sharpe ratio" else bench_p["Max drawdown"]
        st.caption(f"Base {s.base:.0%}; blank = violates min ≤ base ≤ max. Benchmark: {format(ref, fmt)}. Current limits "
                   f"{s.w_min:.0%}–{s.w_max:.0%}. Picking the best historical cell would be overfitting.")

    # ---------------------------------------------------------------- long history
    with ui.card("long"):
        ui.card_header("Longer history, 1994–2026",
                       "VFITX stands in for IEI before 2007; reference VIX = expanding average of past signals; official rule")
        if st.button("Run the longer-history check", key="long_btn") or st.session_state.get("long_done"):
            st.session_state["long_done"] = True
            try:
                lt, lr = U.long_history_results()
            except DataError as exc:
                st.error(str(exc))
            else:
                a, b = st.columns([1.1, 1])
                with a:
                    ui.table(M.fmt_table(lt).T.rename(columns=lambda c: c.replace(" (ann.)", "")), first_label="")
                with b:
                    fig = CH.lines(wealth_path(lr), None, ".1f", height=220, log=True)
                    fig.add_vline(x=pd.Timestamp("2007-01-01"), line=dict(color=CH.FAINT, dash="dash", width=1))
                    CH.show(fig, "long_hist")
                st.caption("1994–2006 was not used in the main backtest, but the rule was designed by people who know "
                           "later history: a retrospective robustness check, not an untouched out-of-sample test. VFITX is "
                           "a mutual fund, not IEI.")

    U.academic_note(
        r"Cost sensitivity reuses gross returns and turnover and applies $R^{net}=R-c\cdot TO\cdot(1+R)$ for each $c$; "
        "breakeven = first cost on a 1 bp grid (0–100 bp) where the strategy's Sharpe ratio falls below the benchmark's. "
        "Timing variants: `vix_daily.shift(1).resample('MS').last()` (official), `vix_daily.resample('MS').last()`, "
        "and the official signal shifted one month; all use the same 1990–2006 reference.")
