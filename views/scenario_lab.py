"""Page 5 - Interactive Scenario Lab: change assumptions, see every result update."""
from dataclasses import replace

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import portfolio as P
from src.metrics import fmt_table
from views import common as U

KEYS = ["Average return (ann.)", "Geometric return (CAGR)", "Volatility (ann.)", "Sharpe ratio",
        "Max drawdown", "Value of $1 at end", "Alpha (ann.)", "Beta", "Information ratio (tracking error)"]


def render():
    U.page_header("Interactive Scenario Lab",
                  "Change the assumptions. Every page of the app uses the scenario set here.")
    months = U.sample_months()

    with st.container(border=True):
        p1, p2, p3 = st.columns([2, 1, 1])
        preset = p1.selectbox("Illustrative presets (transparent assumption changes, not recommendations)",
                              list(U.PRESETS), key="preset_choice")
        p2.button("Apply preset", on_click=U.apply_preset, args=(preset,), width="stretch")
        p3.button("Reset to official base case", on_click=U.reset_official, width="stretch", key="lab_reset")

        c = st.columns(3)
        c[0].slider("Base equity weight (at normal VIX)", 0, 100, step=5, key="sc_base", format="%d%%",
                    help="Strategy's SPY weight when VIX equals its 1990–2006 average. The official benchmark stays 40/60.")
        c[1].slider("Minimum equity weight", 0, 100, step=5, key="sc_wmin", format="%d%%")
        c[2].slider("Maximum equity weight", 0, 100, step=5, key="sc_wmax", format="%d%%")
        c = st.columns(3)
        c[0].slider("Transaction cost per unit traded", 0.0, 100.0, step=1.0, key="sc_cost", format="%.0f bp",
                    help="Applied to value bought + value sold, for both portfolios, at each month-end.")
        c[1].selectbox("First return month", months, key="sc_start",
                       format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"),
                       help="The first month's weight uses the signal observed at the end of the previous month.")
        c[2].selectbox("Last return month", months, key="sc_end",
                       format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"))
        c = st.columns(3)
        c[0].number_input("Initial investment (USD)", min_value=1_000, max_value=100_000_000, step=10_000,
                          key="initial", help="Scales dollar values only; percentages are unchanged.")
        c[1].selectbox("VIX signal timing", list(C.SIGNALS), key="sc_signal", format_func=lambda k: C.SIGNALS[k])
        c[2].toggle("Add matched static benchmark", key="sc_matched",
                    help="Adds a fixed portfolio at your base weight (e.g. 50/50). The official 40/60 benchmark is "
                         "always kept.")

    s = U.scenario()
    problems = P.validate(s, U.market().returns.index)
    if problems:
        for p in problems:
            st.error(p)
        st.stop()
    U.scenario_banner(s)

    matched = st.session_state.sc_matched and abs(s.base - C.W_BASE) > 1e-12
    if st.session_state.sc_matched and not matched:
        st.caption("The matched static benchmark only differs from the official one when the base weight is not 40%.")
    r = U.run(s, matched=matched)
    ref_s = P.Scenario(start=s.start, end=s.end)                # official rule, same months
    ref = U.run(ref_s)
    t = U.perf_table(s, matched=matched)
    t_ref = U.perf_table(ref_s)

    st.markdown("## Scenario vs official rule vs benchmark")
    cmp = pd.DataFrame({"This scenario": t[C.STRATEGY], "Official rule (same period)": t_ref[C.STRATEGY],
                        "Benchmark 40/60": t[C.BENCHMARK]})
    if matched:
        cmp[P.matched_name(s.base)] = t[P.matched_name(s.base)]
    cmp = cmp.reindex(KEYS)

    shown = fmt_table(cmp)
    shown.loc["Alpha (ann.)", "Benchmark 40/60"] = "0.00% (def.)"
    shown.loc["Beta", "Benchmark 40/60"] = "1.000 (def.)"
    st.dataframe(shown, width="stretch")
    st.markdown("**What changed.** " + I.scenario_change(t[C.STRATEGY], t_ref[C.STRATEGY],
                                                         "the official rule over the same months"))
    st.markdown("**Against the benchmark.** " + I.vs_benchmark_sentence(t))

    st.markdown("## Portfolio value")
    initial = st.session_state.initial
    w = r.wealth.drop(columns=[C.MARKET]) * initial
    w.insert(1, "Official rule (same period)", ref.wealth[C.STRATEGY] * initial)
    fig = go.Figure()
    styles = {C.STRATEGY: (CH.TEAL, "solid", 2.6), "Official rule (same period)": (CH.BLUE, "dash", 1.8),
              C.BENCHMARK: (CH.GOLD, "solid", 2.2)}
    for n, ser in w.items():
        col, d, wd = styles.get(n, ("#7C8FB8", "dot", 1.8))
        fig.add_scatter(x=ser.index, y=ser, mode="lines", name="This scenario" if n == C.STRATEGY else n,
                        line=dict(color=col, dash=d, width=wd), hovertemplate="$%{y:,.0f}")
    CH.layout(fig, "Portfolio value (USD)", "$,.0f", height=400)
    CH.show(fig, "lab_value")
    k = st.columns(3)
    for col, n in zip(k, [C.STRATEGY, "Official rule (same period)", C.BENCHMARK]):
        U.kpi(col, ("This scenario" if n == C.STRATEGY else n) + " · end value", f"${w[n].iloc[-1]:,.0f}",
              f"from ${initial:,.0f} at {w.index[0]:%b %Y} month-end")

    st.markdown("## Allocation, turnover and trading costs")
    a, b = st.columns([1.6, 1])
    with a:
        wt = pd.DataFrame({"This scenario": r.w_held, "Official rule": ref.w_held,
                           C.BENCHMARK: pd.Series(C.W_BASE, index=r.w_held.index)})
        fig = go.Figure()
        for n, col, d in [("This scenario", CH.TEAL, "solid"), ("Official rule", CH.BLUE, "dash"),
                          (C.BENCHMARK, CH.GOLD, "solid")]:
            fig.add_scatter(x=wt.index, y=wt[n], mode="lines", name=n, line=dict(color=col, dash=d, width=2),
                            line_shape="hv", hovertemplate="%{y:.0%}")
        CH.layout(fig, "SPY weight held", ".0%", height=320)
        CH.show(fig, "lab_weights")
    with b:
        costs = P.dollar_costs(r, initial)
        costs_ref = P.dollar_costs(ref, initial)
        rows = {"Avg. SPY weight held": [f"{r.w_held.mean():.1%}", f"{ref.w_held.mean():.1%}", f"{C.W_BASE:.0%}"],
                "Turnover p.a. (two-sided)": [f"{U.ann_turnover(r.turnover[C.STRATEGY]):.0%}",
                                              f"{U.ann_turnover(ref.turnover[C.STRATEGY]):.0%}",
                                              f"{U.ann_turnover(r.turnover[C.BENCHMARK]):.0%}"],
                "Cost drag p.a.": [f"{12 * s.cost * r.turnover[C.STRATEGY].mean():.2%}",
                                   f"{12 * ref_s.cost * ref.turnover[C.STRATEGY].mean():.2%}",
                                   f"{12 * s.cost * r.turnover[C.BENCHMARK].mean():.2%}"],
                "Total trading costs (USD)": [f"${costs[C.STRATEGY].sum():,.0f}", f"${costs_ref[C.STRATEGY].sum():,.0f}",
                                              f"${costs[C.BENCHMARK].sum():,.0f}"]}
        st.dataframe(pd.DataFrame(rows, index=["Scenario", "Official rule", "Benchmark"]).T, width="stretch")
        st.caption("Turnover = value bought + value sold as a share of month-end value (two-sided). "
                   "Cost drag = 12 × cost × average monthly turnover.")

    st.markdown("## Downloads")
    export = pd.concat([
        r.returns.add_suffix(" net return"), r.gross.add_suffix(" gross return"),
        r.signal.rename("VIX signal (observed previous month-end)"),
        r.w_free.rename("Strategy SPY weight unclipped"), r.w_held.rename("Strategy SPY weight held"),
        r.w_drift.rename("Strategy SPY weight drifted (pre-trade)"), r.w_target.rename("Strategy SPY target (set at month-end)"),
        r.turnover.add_suffix(" turnover (two-sided)"), costs.add_suffix(" trading cost USD"),
        r.rf.rename("Risk-free rate (monthly)"),
        (r.wealth.loc[r.returns.index] * initial).add_suffix(" value USD")], axis=1)
    d = st.columns(3)
    d[0].download_button("Monthly returns, weights & costs (CSV)", export.to_csv(index_label="Month"),
                         "balanceinvest_monthly.csv", "text/csv", width="stretch")
    d[1].download_button("Scenario assumptions (JSON)", U.metadata(s, {"initial_investment_usd": initial,
                                                                      "reference_vix": r.vix_ref}),
                         "balanceinvest_assumptions.json", "application/json", width="stretch")
    d[2].download_button("Performance table (CSV)", t.to_csv(index_label="Measure"),
                         "balanceinvest_scenario_performance.csv", "text/csv", width="stretch")

    U.academic_note(
        "The official rule column reruns the notebook parameters (40% base, 20–60%, 10 bp, previous-day VIX) on "
        "the months you selected, so differences come only from the changed assumptions. Changing the start "
        "month keeps the first month's weight from the previous month-end signal (data from Jan 2007 / 1990 VIX "
        "history), so no return month is lost. Presets change parameters only; none is presented as optimal.")
