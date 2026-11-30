"""Performance: the required measures, each interpreted, plus calendar-year and rolling views."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import metrics as M
from views import common as U
from views import ui

S, B = C.STRATEGY, C.BENCHMARK
ORDER = ["Average return (ann.)", "Geometric return (CAGR)", "Volatility (ann.)", "Sharpe ratio",
         "Max drawdown", "Value of $1 at end", "Alpha (ann.)", "Beta", "t-stat of alpha",
         "Information ratio (tracking error)", "Return difference (ann.)", "Tracking error (ann.)",
         "Information ratio (regression)"]
REQUIRED = {"Average return (ann.)", "Volatility (ann.)", "Sharpe ratio", "Alpha (ann.)", "Beta",
            "Information ratio (tracking error)"}
HIGHER_BETTER = {"Average return (ann.)": True, "Geometric return (CAGR)": True, "Volatility (ann.)": False,
                 "Sharpe ratio": True, "Max drawdown": True, "Value of $1 at end": True}


def render():
    s = U.checked_scenario()
    matched = st.session_state.sc_matched and abs(s.base - C.W_BASE) > 1e-12
    r = U.run(s, matched=matched)
    t = U.perf_table(s, matched=matched)
    ui.page_title("Performance", "Every measure the assignment requires, with what it means for the client.",
                  ui.scenario_chip(s.is_official(), s.describe()))

    g = lambda k, c=S: t.loc[k, c]
    ui.kpi_row([
        dict(label="Average return p.a.", value=ui.pct(g("Average return (ann.)")),
             delta=ui.pp(g("Average return (ann.)") - g("Average return (ann.)", B)),
             good=g("Average return (ann.)") >= g("Average return (ann.)", B), sub=f"Benchmark {ui.pct(g('Average return (ann.)', B))}"),
        dict(label="Volatility p.a.", value=ui.pct(g("Volatility (ann.)")),
             delta=ui.pp(g("Volatility (ann.)") - g("Volatility (ann.)", B)),
             good=g("Volatility (ann.)") <= g("Volatility (ann.)", B), sub=f"Benchmark {ui.pct(g('Volatility (ann.)', B))}"),
        dict(label="Sharpe ratio", value=ui.num(g("Sharpe ratio")), delta=ui.num(g("Sharpe ratio") - g("Sharpe ratio", B), sign=True),
             good=g("Sharpe ratio") >= g("Sharpe ratio", B), sub=f"Benchmark {ui.num(g('Sharpe ratio', B))}"),
        dict(label="Alpha p.a.", value=ui.pct(g("Alpha (ann.)"), sign=True), sub=f"t-stat {ui.num(g('t-stat of alpha'), 2)}",
             tip="12 × intercept of the excess-return regression on the 40/60 benchmark."),
        dict(label="Beta vs 40/60", value=ui.num(g("Beta")), sub="not annualized"),
        dict(label="Information ratio", value=ui.num(g("Information ratio (tracking error)"), sign=True),
             sub=f"regression IR {ui.num(g('Information ratio (regression)'), sign=True)}",
             tip="Headline: active return ÷ tracking error. Regression IR: 12α ÷ (√12 σ(ε))."),
    ])

    with ui.card("wealth"):
        ui.card_header("Cumulative wealth", "Growth of $1, both portfolios start at 1, net of trading costs")
        c1, c2, _ = st.columns([1.2, 1.4, 4], vertical_alignment="center")
        scale = c1.segmented_control("Scale", ["Linear", "Log"], default="Linear", key="perf_scale",
                                     label_visibility="collapsed")
        spy = c2.toggle("Show SPY", key="perf_spy")
        cols = [x for x in r.returns.columns if x != C.MARKET] + ([C.MARKET] if spy else [])
        CH.lines(r.wealth[cols], None, ".2f", key="perf_wealth", height=330, log=(scale == "Log"))

    with ui.card("table"):
        ui.card_header("Performance measures", "Monthly data, net of costs · ★ required by the assignment · "
                                               "relative measures vs the 40/60 benchmark · N/A = not defined")
        rows = {}
        for k in ORDER:
            label = ("★ " if k in REQUIRED else "") + k
            vals = {}
            for col in t.columns:
                v = t.loc[k, col]
                txt = M.fmt_value(k, v)
                if col == B and k in ("Alpha (ann.)", "Beta"):
                    txt = f"<span class='m'>{txt} (def.)</span>"
                elif col == S and k in HIGHER_BETTER and pd.notna(v):
                    better = (v > t.loc[k, B]) == HIGHER_BETTER[k] if abs(v - t.loc[k, B]) > 1e-12 else None
                    txt = txt if better is None else f"<span class='{'pos' if better else 'neg'}'>{txt}</span>"
                vals[col] = txt
            vals["Interpretation"] = I.metric_reading(k, t)
            rows[label] = vals
        ui.table(pd.DataFrame(rows).T, right=list(t.columns), notes=["Interpretation"], first_label="Measure")
        st.markdown(f"<div class='bi-disc'>{I.vs_benchmark_sentence(t)}</div>", unsafe_allow_html=True)
        st.download_button("Download table (CSV)", t.reindex(ORDER).to_csv(index_label="Measure"),
                           "balanceinvest_performance.csv", "text/csv")

    a, b = st.columns(2)
    with a, ui.card("years"):
        yearly = M.calendar_returns(r.returns[[S, B]])
        months = yearly.pop("Months")
        labels = [f"{y}*" if m < 12 else str(y) for y, m in months.items()]
        ui.card_header("Calendar-year returns",
                       "* partial year: " + ", ".join(f"{y} ({m} months)" for y, m in months.items() if m < 12)
                       if (months < 12).any() else "Compounded monthly returns")
        CH.bars(yearly.set_axis(labels), None, ".0%", key="perf_years", height=300)
    with b, ui.card("relative"):
        ui.card_header("Relative wealth", "Strategy ÷ benchmark; rising = strategy ahead since the start")
        rel = (r.wealth[S] / r.wealth[B]).rename("Relative wealth")
        fig = go.Figure(go.Scatter(x=rel.index, y=rel, mode="lines", line=dict(color=CH.INK, width=1.8),
                                   hovertemplate="%{y:.3f}<extra></extra>"))
        fig.add_hline(y=1, line=dict(color=CH.FAINT, dash="dash", width=1))
        CH.layout(fig, None, ".2f", height=300, legend=False)
        CH.show(fig, "relative")

    with ui.card("rolling"):
        ui.card_header(f"Rolling {C.ROLL}-month measures", "Is the result stable over time?")
        if len(r.returns) < C.ROLL + 1:
            st.caption(f"Select at least {C.ROLL + 1} months to see rolling measures.")
        else:
            roll = M.rolling(r.returns[[S, B]], r.rf)
            tabs = st.tabs(["Sharpe ratio", "Volatility", "Beta vs benchmark", "Active return"])
            with tabs[0]:
                sh = roll["sharpe"].dropna()
                CH.lines(sh, None, ".2f", key="roll_sh", height=260)
                st.caption(f"Strategy ahead in {(sh[S] > sh[B]).mean():.0%} of {len(sh)} overlapping windows; only "
                           f"{len(r.returns) // C.ROLL} are non-overlapping, so read this as which periods favoured the "
                           "strategy (crises), not as a probability.")
            with tabs[1]:
                CH.lines(roll["vol"].dropna(), None, ".1%", key="roll_vol", height=260)
            with tabs[2]:
                bta = roll["beta"].dropna()
                fig = go.Figure(go.Scatter(x=bta.index, y=bta, mode="lines", line=dict(color=CH.INK, width=1.8),
                                           hovertemplate="%{y:.2f}<extra>beta</extra>"))
                fig.add_hline(y=1, line=dict(color=CH.FAINT, dash="dash", width=1))
                CH.layout(fig, None, ".2f", height=260, legend=False)
                CH.show(fig, "roll_beta")
                st.caption("Below 1 in stormy periods (less equity than the benchmark), above 1 in long calm periods.")
            with tabs[3]:
                act = roll["active"].dropna()
                fig = go.Figure()
                fig.add_scatter(x=act.index, y=act.clip(lower=0), mode="lines", line=dict(width=0), fill="tozeroy",
                                fillcolor="rgba(21,128,61,0.14)", hoverinfo="skip", showlegend=False)
                fig.add_scatter(x=act.index, y=act.clip(upper=0), mode="lines", line=dict(width=0), fill="tozeroy",
                                fillcolor="rgba(220,38,38,0.12)", hoverinfo="skip", showlegend=False)
                fig.add_scatter(x=act.index, y=act, mode="lines", line=dict(color=CH.INK, width=1.4),
                                hovertemplate="%{y:.2%}<extra>active return p.a.</extra>", showlegend=False)
                CH.layout(fig, None, ".1%", height=260, legend=False)
                CH.show(fig, "roll_active")

    with st.expander("Two information ratios, and the regression against SPY"):
        st.markdown(
            r"- **Tracking-error IR (headline):** $\dfrac{12\,\overline{R-R^b}}{\sqrt{12}\,\sigma(R-R^b)}$ — beat the benchmark in raw returns?" "\n"
            r"- **Regression IR:** $\dfrac{12\,\alpha}{\sqrt{12}\,\sigma(\varepsilon)}$ — anything left after adjusting for beta?" "\n\n"
            "With beta below 1 the strategy is *expected* to trail when the benchmark rises; if it trails by less, alpha "
            "is positive even though the raw difference is negative. The t-statistic α / (σ(ε)/√T) is approximate "
            "(it ignores the estimation error of beta).")
        vs = pd.DataFrame({n: M.alpha_beta_ir(r.returns[n], r.returns[C.MARKET], r.rf) for n in (S, B)})
        ui.table(M.fmt_table(vs), first_label="Regression on SPY excess returns")

    U.academic_note(
        r"Annualized return $=12\bar R$; CAGR $=\left(\prod(1+R_t)\right)^{12/T}-1$; volatility $=\sqrt{12}\,\sigma(R)$; "
        r"Sharpe $=\dfrac{12\,\overline{R-R^f}}{\sqrt{12}\,\sigma(R-R^f)}$; regression "
        r"$R_t-R^f_t=\alpha+\beta(R^b_t-R^f_t)+\varepsilon_t$, $\beta=\operatorname{cov}/\operatorname{var}$ (ddof = 1). "
        f"T = {len(r.returns)}; $R^f$ = FRED TB3MS / 100 / 12.")
