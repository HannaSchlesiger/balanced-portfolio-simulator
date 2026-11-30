"""Page 6 - Robustness & Transaction Costs (notebook Section 6)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import metrics as M
from src.data import DataError
from views import common as U


def render():
    s = U.checked_scenario()
    U.page_header("Robustness & Transaction Costs",
                  "Does the result survive other costs, signal timing, limits and a longer history?")
    U.scenario_banner(s)
    cost_tab, be, timing, held, w_avg, fixed_tab = U.robustness(**s.as_dict())

    # ------------------------------------------------------------------ costs
    st.markdown("## Transaction cost sensitivity")
    st.markdown("Same gross returns and turnover, different cost rates. Measured costs for these two ETFs are well "
                "under 1 bp per unit traded (half the bid-ask spread, $0 commission); the base case assumes 10 bp "
                "to stay conservative; 50 bp is Lecture 4's single-stock retail figure.")
    view = pd.DataFrame({
        "Sharpe strategy": cost_tab["Sharpe strategy"].map(U.num),
        "Sharpe benchmark": cost_tab["Sharpe benchmark"].map(U.num),
        "CAGR strategy": cost_tab["CAGR strategy"].map(U.pct),
        "CAGR benchmark": cost_tab["CAGR benchmark"].map(U.pct),
        "CAGR difference": cost_tab["CAGR difference"].map(lambda x: f"{x * 100:+.2f} pp"),
        "Avg. return strategy": cost_tab["Average return strategy"].map(U.pct),
        "Avg. return benchmark": cost_tab["Average return benchmark"].map(U.pct),
        "Cost drag strategy p.a.": cost_tab["Annual cost drag strategy"].map(U.pct),
        "Cost drag benchmark p.a.": cost_tab["Annual cost drag benchmark"].map(U.pct)})
    view.index = [f"{b} bp" for b in view.index]
    st.dataframe(view, width="stretch")
    st.caption(f"Turnover does not depend on the cost rate: strategy "
               f"{12 * U.run(s).turnover[C.STRATEGY].mean():.0%} and benchmark "
               f"{12 * U.run(s).turnover[C.BENCHMARK].mean():.0%} of portfolio value per year (two-sided).")
    fig = go.Figure()
    for col, n in [("Sharpe strategy", C.STRATEGY), ("Sharpe benchmark", C.BENCHMARK)]:
        fig.add_scatter(x=cost_tab.index, y=cost_tab[col], name=n, mode="lines+markers",
                        line=dict(color=CH.color(n), width=2), marker=dict(size=8), hovertemplate="%{y:.3f}")
    if be is not None and be[0] != "already_below":
        fig.add_vline(x=be[0], line=dict(color=CH.LOSS, dash="dash", width=1),
                      annotation_text=f"breakeven {be[0]} bp", annotation_font_color=CH.LOSS)
    CH.layout(fig, "Sharpe ratio", ".3f", x_title="Cost per unit traded (bp)", height=320)
    CH.show(fig, "cost_sharpe")
    st.markdown(f"**Breakeven.** {I.breakeven_sentence(be, s.cost_bps)}")
    st.caption("Search as in the notebook: 0 to 100 bp in 1 bp steps; the first cost at which the strategy's "
               "Sharpe ratio falls below the benchmark's is reported. If none, no breakeven is invented.")

    # ------------------------------------------------------------------ timing and limits
    st.markdown("## Signal timing and equity limits (notebook Section 6.1)")
    tv = M.fmt_table(timing.T).T
    st.dataframe(tv, width="stretch")
    main, same = timing.iloc[0], timing.loc["Same-day month-end VIX"]
    late, free = timing.loc["VIX one month older"], timing.loc["No limits on equity weight (0-100%)"]
    bench = timing.loc["Benchmark 40/60"]
    w_free = held["No limits on equity weight (0-100%)"]
    st.markdown(
        f"- **Same-day VIX** (Sharpe {same['Sharpe ratio']:.3f} vs {main['Sharpe ratio']:.3f}) is *potentially "
        "optimistic*: VIX closes 15 minutes after the ETFs, so the same-day close is not fully known when trading.\n"
        f"- **One-month-old VIX** (Sharpe {late['Sharpe ratio']:.3f} vs benchmark {bench['Sharpe ratio']:.3f}): "
        f"{'the advantage disappears' if late['Sharpe ratio'] < bench['Sharpe ratio'] else 'the advantage survives'}. "
        "The rule depends on reacting quickly.\n"
        f"- **No limits (0–100%)** (Sharpe {free['Sharpe ratio']:.3f}): the weight would have ranged from "
        f"{w_free.min():.0%} ({w_free.idxmin():%b %Y}) to {w_free.max():.0%} ({w_free.idxmax():%b %Y}). "
        "Weights far above 60% are outside a near-retiree's mandate, which is why the limits were set from client "
        "preferences *before* looking at results.")

    # ------------------------------------------------------------------ fixed mix
    st.markdown("## Is it just more equity? Fixed-mix diagnostic (notebook Section 5.3)")
    st.dataframe(M.fmt_table(fixed_tab), width="stretch")
    fx = fixed_tab.columns[1]
    st.markdown(
        f"A static portfolio at the strategy's **realised average** SPY weight ({w_avg:.1%}) had volatility "
        f"{fixed_tab.loc['Volatility (ann.)', fx]:.2%} versus {fixed_tab.loc['Volatility (ann.)', C.STRATEGY]:.2%} "
        "for the strategy. "
        + ("With the same average exposure the static mix was more volatile, so the lower risk comes from *when* "
           "equity is held (the VIX timing), not from how much."
           if fixed_tab.loc['Volatility (ann.)', fx] > fixed_tab.loc['Volatility (ann.)', C.STRATEGY]
           else "The static mix was not more volatile, so this sample does not show a timing benefit.")
        + " This average is known only after the backtest: the fixed mix is a retrospective diagnostic, "
          "not an investable alternative.")

    # ------------------------------------------------------------------ grid
    st.markdown("## Sensitivity to the equity limits")
    st.caption("A transparent grid around the mandate. It shows how fragile the result is; it is **not** an "
               "optimisation, and no cell is recommended. Choosing the best historical cell would be overfitting.")
    metric = st.radio("Show", ["Sharpe ratio", "Max drawdown"], horizontal=True, key="grid_metric")
    sharpe, mdd, bench_p = U.grid(**s.as_dict())
    z = sharpe if metric == "Sharpe ratio" else mdd
    ref = bench_p["Sharpe ratio"] if metric == "Sharpe ratio" else bench_p["Max drawdown"]
    fmt = ".3f" if metric == "Sharpe ratio" else ".1%"
    text = z.map(lambda v: "" if pd.isna(v) else format(v, fmt))
    fig = go.Figure(go.Heatmap(z=z.values, x=[f"max {c}" for c in z.columns], y=[f"min {i}" for i in z.index],
                               text=text.values, texttemplate="%{text}", colorscale=[[0, "#F1F5F9"], [1, "#0F7C7A"]],
                               hovertemplate="%{y}, %{x}: %{z:" + fmt + "}<extra></extra>",
                               colorbar=dict(title=metric, tickformat=fmt)))
    CH.layout(fig, None, None, height=320, legend=False, hover="closest")
    CH.show(fig, "bounds_grid")
    st.caption(f"Base weight {s.base:.0%}; blank cells violate min ≤ base ≤ max. Benchmark 40/60 for comparison: "
               f"{format(ref, fmt)}. Current limits: {s.w_min:.0%}–{s.w_max:.0%}.")

    # ------------------------------------------------------------------ long history
    st.markdown("## Longer history 1994–2026 with VFITX (notebook Section 6.2)")
    st.markdown("IEI exists only since 2007. Here the Vanguard Intermediate-Term Treasury Fund (VFITX) stands in, and "
                "the 'normal' VIX is the **expanding average of all signals up to that month**, so only past "
                "information is used. Official rule parameters (40%, 20–60%, 10 bp).")
    if st.button("Run the longer-history check", key="long_btn") or st.session_state.get("long_done"):
        st.session_state["long_done"] = True
        try:
            lt, lr = U.long_history_results()
        except DataError as exc:
            st.error(str(exc))
        else:
            st.dataframe(M.fmt_table(lt), width="stretch")
            fig = CH.lines(U.P.wealth_path(lr), "Value of $1 invested", ".2f", height=320)
            fig.add_vline(x=pd.Timestamp("2007-01-01"), line=dict(color=CH.GREY, dash="dash", width=1),
                          annotation_text="start of official sample", annotation_font_color=CH.SLATE)
            CH.show(fig, "long_hist")
            st.caption("1994–2006 was not used in the main backtest, but the strategy was designed by people who "
                       "know 2008–2022 and this period was examined afterwards. It is a retrospective robustness "
                       "check, not an untouched out-of-sample test. VFITX is a mutual fund, not IEI.")

    U.academic_note(
        "Cost sensitivity reuses `gross` and `turnover` from the active scenario and applies "
        r"$R^{net}=R-c\cdot TO\cdot(1+R)$ for each $c$. Timing variants: previous-day signal "
        "`vix_daily.shift(1).resample('MS').last()`, same-day `vix_daily.resample('MS').last()`, one-month delay "
        "`signal.shift(1)`; all with the same 1990–2006 reference.")
