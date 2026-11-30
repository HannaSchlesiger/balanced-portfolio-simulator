"""Scenario Lab: configure assumptions on the left, see live results on the right."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import portfolio as P
from src.metrics import fmt_value
from views import common as U
from views import ui

S, B = C.STRATEGY, C.BENCHMARK
OFF = "Official rule"
KEYS = ["Geometric return (CAGR)", "Average return (ann.)", "Volatility (ann.)", "Sharpe ratio", "Max drawdown",
        "Value of $1 at end", "Alpha (ann.)", "Beta", "Information ratio (tracking error)"]


def _load_preset():
    U.apply_preset(st.session_state.preset_choice)


def render():
    ui.page_title("Scenario Lab", "Change the assumptions and compare with the official academic base case. "
                                  "Every page of the app follows the scenario applied here.")
    months = U.sample_months()
    left, right = st.columns([1, 2.35], gap="medium")

    with left, ui.card("config"):
        ui.card_header("Configuration", "Hypothetical assumptions, not recommendations")
        st.selectbox("Load a preset", list(U.PRESETS), key="preset_choice", on_change=_load_preset,
                     help="Each preset changes transparent assumptions only. None is presented as optimal.")
        with st.form("scenario_form", border=False):
            st.number_input("Initial investment (USD)", min_value=1_000, max_value=100_000_000, step=10_000, key="initial")
            st.slider("Base equity weight", 0, 100, step=5, key="sc_base", format="%d%%",
                      help="SPY weight when VIX equals its 1990–2006 average. The official benchmark stays 40/60.")
            c1, c2 = st.columns(2)
            c1.slider("Minimum equity", 0, 100, step=5, key="sc_wmin", format="%d%%")
            c2.slider("Maximum equity", 0, 100, step=5, key="sc_wmax", format="%d%%")
            st.slider("Transaction cost", 0.0, 100.0, step=1.0, key="sc_cost", format="%.0f bp",
                      help="Per unit of value traded (bought + sold), both portfolios, at each month-end.")
            c1, c2 = st.columns(2)
            c1.selectbox("First month", months, key="sc_start", format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"))
            c2.selectbox("Last month", months, key="sc_end", format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"))
            st.selectbox("VIX signal timing", list(C.SIGNALS), key="sc_signal", format_func=lambda k: C.SIGNALS[k])
            st.toggle("Add matched static benchmark", key="sc_matched",
                      help="A fixed mix at your base weight, shown next to the official 40/60 benchmark.")
            b1, b2 = st.columns(2)
            b1.form_submit_button("Apply scenario", type="primary", width="stretch")
            b2.form_submit_button("Reset to base case", on_click=U.reset_official, width="stretch")
        st.caption("Changes take effect when you press Apply. The 40/60 benchmark is never redefined.")

    s = U.scenario()
    problems = P.validate(s, U.market().returns.index)
    with right:
        if problems:
            for p in problems:
                st.error(p)
            return
        results(s)


def results(s):
    initial = st.session_state.initial
    matched = st.session_state.sc_matched and abs(s.base - C.W_BASE) > 1e-12
    r = U.run(s, matched=matched)
    ref_s = P.Scenario(start=s.start, end=s.end)
    ref = U.run(ref_s)
    t, t_ref = U.perf_table(s, matched=matched), U.perf_table(ref_s)

    ui.html(f"<div style='display:flex;justify-content:space-between;align-items:center'>"
            f"{ui.scenario_chip(s.is_official(), s.describe())}"
            f"<span style='font-size:12px;color:{ui.MUTED}'>Deltas vs the official rule over the same months</span></div>")
    g, h = (lambda k: t.loc[k, S]), (lambda k: t_ref.loc[k, S])
    ui.kpi_row([
        dict(label="Final value", value=ui.usd(initial * g("Value of $1 at end")),
             delta=f"{'+' if g('Value of $1 at end') >= h('Value of $1 at end') else '−'}"
                   f"{ui.usd(initial * abs(g('Value of $1 at end') - h('Value of $1 at end')))}",
             good=None if abs(g("Value of $1 at end") - h("Value of $1 at end")) < 1e-9 else g("Value of $1 at end") > h("Value of $1 at end"),
             sub=f"Official {ui.usd(initial * h('Value of $1 at end'))}"),
        dict(label="CAGR", value=ui.pct(g("Geometric return (CAGR)")), delta=ui.pp(g("Geometric return (CAGR)") - h("Geometric return (CAGR)")),
             good=_good(g("Geometric return (CAGR)") - h("Geometric return (CAGR)"), True), sub=f"Official {ui.pct(h('Geometric return (CAGR)'))}"),
        dict(label="Volatility", value=ui.pct(g("Volatility (ann.)")), delta=ui.pp(g("Volatility (ann.)") - h("Volatility (ann.)")),
             good=_good(g("Volatility (ann.)") - h("Volatility (ann.)"), False), sub=f"Official {ui.pct(h('Volatility (ann.)'))}"),
        dict(label="Sharpe ratio", value=ui.num(g("Sharpe ratio")), delta=ui.num(g("Sharpe ratio") - h("Sharpe ratio"), sign=True),
             good=_good(g("Sharpe ratio") - h("Sharpe ratio"), True), sub=f"Official {ui.num(h('Sharpe ratio'))}"),
        dict(label="Max drawdown", value=ui.pct(g("Max drawdown")), delta=ui.pp(g("Max drawdown") - h("Max drawdown")),
             good=_good(g("Max drawdown") - h("Max drawdown"), True), sub=f"Official {ui.pct(h('Max drawdown'))}"),
    ])

    with ui.card("lab-chart"):
        ui.card_header("Scenario vs official rule vs benchmark", "Portfolio value in USD, net of trading costs")
        w = r.wealth.drop(columns=[C.MARKET]) * initial
        w.insert(1, OFF, ref.wealth[S] * initial)
        styles = {S: (CH.INK, "solid", 2.2), OFF: (CH.MUTED, "dot", 1.6), B: (CH.FAINT, "dash", 1.9)}
        fig = go.Figure()
        for n, ser in w.items():
            col, d, wd = styles.get(n, (CH.LINE2, "dashdot", 1.6))
            fig.add_scatter(x=ser.index, y=ser, mode="lines", name="This scenario" if n == S else n,
                            line=dict(color=col, dash=d, width=wd), hovertemplate="$%{y:,.0f}")
        CH.layout(fig, None, "$,.0f", height=300)
        CH.show(fig, "lab_value")

    a, b = st.columns([1, 1.25])
    with a, ui.card("lab-alloc"):
        ui.card_header("Allocation and trading", "This scenario · official rule")
        costs, costs_ref = P.dollar_costs(r, initial), P.dollar_costs(ref, initial)
        w_now = float(r.w_target.iloc[-1])
        ui.html(f"<table class='bi-table'><tbody>"
                f"<tr><td>SPY · latest target</td><td class='r'>{w_now:.1%}<div style='margin-top:5px'>{ui.bar(w_now)}</div></td>"
                f"<td class='r m'>{float(ref.w_target.iloc[-1]):.1%}</td></tr>"
                f"<tr><td>IEI · latest target</td><td class='r'>{1 - w_now:.1%}<div style='margin-top:5px'>{ui.bar(1 - w_now)}</div></td>"
                f"<td class='r m'>{1 - float(ref.w_target.iloc[-1]):.1%}</td></tr></tbody></table>")
        ui.rows([
            ("Average SPY weight held", None, f"{r.w_held.mean():.1%}", f"official {ref.w_held.mean():.1%}"),
            ("Turnover per year", "two-sided", f"{12 * r.turnover[S].mean():.0%}", f"official {12 * ref.turnover[S].mean():.0%}"),
            ("Cost drag per year", None, f"{12 * s.cost * r.turnover[S].mean():.2%}",
             f"official {12 * ref_cost(ref) * ref.turnover[S].mean():.2%}"),
            ("Total trading costs", None, ui.usd(costs[S].sum()), f"official {ui.usd(costs_ref[S].sum())}"),
        ])
        CH.area(r.w_held.rename("SPY weight"), key="lab_weights", height=120, ref=C.W_BASE)
    with b, ui.card("lab-table"):
        ui.card_header("Risk and return", "Scenario · official rule (same months) · official 40/60 benchmark")
        cols = {"This scenario": t[S], OFF: t_ref[S], "Benchmark 40/60": t[B]}
        if matched:
            cols["Matched static"] = t[P.matched_name(s.base)]
        cmp = pd.DataFrame(cols).reindex(KEYS)
        shown = pd.DataFrame({c: [fmt_value(k, cmp.loc[k, c]) for k in KEYS] for c in cmp.columns},
                             index=[k.replace(" (ann.)", "").replace("Geometric return (CAGR)", "CAGR")
                                    .replace("Information ratio (tracking error)", "Information ratio") for k in KEYS])
        shown.loc["Alpha", "Benchmark 40/60"] = "<span class='m'>0.00% (def.)</span>"
        shown.loc["Beta", "Benchmark 40/60"] = "<span class='m'>1.000 (def.)</span>"
        ui.table(shown, first_label="")

    with ui.card("lab-interp"):
        ui.card_header("Interpretation", "Generated from the numbers above")
        ui.insights([
            ("What changed", "vs the official rule",
             I.scenario_change(t[S], t_ref[S], "the official rule over the same months")),
            ("Against the benchmark", "vs fixed 40/60", I.vs_benchmark_sentence(t)),
        ])

    export = pd.concat([
        r.returns.add_suffix(" net return"), r.gross.add_suffix(" gross return"),
        r.signal.rename("VIX signal (observed previous month-end)"),
        r.w_free.rename("Strategy SPY weight unclipped"), r.w_held.rename("Strategy SPY weight held"),
        r.w_drift.rename("Strategy SPY weight drifted (pre-trade)"), r.w_target.rename("Strategy SPY target (set at month-end)"),
        r.turnover.add_suffix(" turnover (two-sided)"), P.dollar_costs(r, initial).add_suffix(" trading cost USD"),
        r.rf.rename("Risk-free rate (monthly)"),
        (r.wealth.loc[r.returns.index] * initial).add_suffix(" value USD")], axis=1)
    with st.container(horizontal=True, gap="small"):
        st.download_button("Monthly data (CSV)", export.to_csv(index_label="Month"), "balanceinvest_monthly.csv",
                           "text/csv", icon=":material/download:")
        st.download_button("Assumptions (JSON)", U.metadata(s, {"initial_investment_usd": initial,
                                                               "reference_vix": r.vix_ref}),
                           "balanceinvest_assumptions.json", "application/json", icon=":material/download:")
        st.download_button("Performance table (CSV)", t.to_csv(index_label="Measure"),
                           "balanceinvest_scenario_performance.csv", "text/csv", icon=":material/download:")

    U.academic_note(
        "The official-rule column reruns the base-case parameters (40% base, 20–60%, 10 bp, previous-day VIX) on the "
        "selected months, so differences come only from the changed assumptions. A later start month keeps the first "
        "month's weight from the previous month-end signal, so no return month is lost.")


def ref_cost(ref):
    return ref.scenario.cost


def _good(diff, higher_is_better):
    if abs(diff) < 1e-9:
        return None
    return (diff > 0) == higher_is_better
