"""Page 1 - Investment Overview: the whole proposition in 30 seconds."""
import pandas as pd
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from views import common as U


def render():
    s = U.checked_scenario()
    r = U.run(s)
    t = U.perf_table(s)
    U.page_header("Investment Overview",
                  "A volatility-managed 40/60 portfolio for risk-averse US investors approaching retirement.")
    U.scenario_banner(s)

    left, right = st.columns([1.35, 1])
    with left:
        st.markdown(
            "**The idea.** Hold US large-cap stocks (SPY) and intermediate US Treasuries (IEI). Each month-end, "
            "set the stock weight to 40% × *normal VIX* ÷ *current VIX*, kept between 20% and 60%. "
            "When markets are calm the portfolio holds a little more equity; when expected volatility "
            "spikes it holds less. The rest goes to Treasuries.\n\n"
            "**Objective.** A smoother path and smaller worst-case losses than a static 40/60 portfolio, "
            "accepting that this may cost some return.")
    with right:
        with st.container(border=True):
            facts = {
                "Target investor": "Risk-averse US investor, long horizon, near retirement",
                "Assets": "SPY (S&P 500) · IEI (3–7y US Treasuries), USD",
                "Benchmark": "Fixed 40% SPY / 60% IEI, rebalanced monthly, same costs",
                "Sample": f"{pd.Timestamp(s.start):%b %Y} – {pd.Timestamp(s.end):%b %Y} · {len(r.returns)} monthly returns",
                "Rebalancing": "Monthly, at the last close of the month",
                "Assumptions": f"Limits {s.w_min:.0%}–{s.w_max:.0%} · base {s.base:.0%} · {s.cost_bps:g} bp per unit traded",
            }
            st.markdown("\n".join(f"- **{k}:** {v}" for k, v in facts.items()))

    st.markdown("## Key results, net of trading costs")
    rows = [("Average return (ann.)", "Avg. return p.a.", False, U.pct),
            ("Geometric return (CAGR)", "CAGR", False, U.pct),
            ("Volatility (ann.)", "Volatility p.a.", True, U.pct),
            ("Sharpe ratio", "Sharpe ratio", False, U.num),
            ("Max drawdown", "Max drawdown", False, U.pct),
            ("Value of $1 at end", "$1 grows to", False, lambda x: f"${x:.2f}")]
    for col, (key, label, inverse, f) in zip(st.columns(6), rows):
        sv, bv = t.loc[key, C.STRATEGY], t.loc[key, C.BENCHMARK]
        diff = sv - bv
        delta = f"{diff:+.3f}" if f is U.num or key == "Value of $1 at end" else f"{diff * 100:+.2f} pp"
        U.kpi(col, label, f(sv), f"Benchmark 40/60: {f(bv)}", delta=delta, inverse=inverse,
              help=I.METRIC_HELP[key])

    st.markdown("## Growth of $1")
    c1, c2 = st.columns([3, 1])
    with c2:
        show_spy = st.toggle("Show SPY for context", value=False)
        log = st.toggle("Logarithmic axis", value=False)
    cols = [C.STRATEGY, C.BENCHMARK] + ([C.MARKET] if show_spy else [])
    with c1:
        st.caption("All series start at exactly 1 at the month-end before the first return.")
    CH.lines(r.wealth[cols], "Value of $1 invested", ".2f", key="ov_wealth", height=400, log=log)

    st.markdown("## Investment summary")
    st.caption("Generated from the results above; the text changes when the assumptions change.")
    summary = I.overview_summary(t)
    a, b = st.columns(2)
    for i, (q, ans) in enumerate(summary.items()):
        (a if i % 2 == 0 else b).markdown(f"<div class='bi-qa'><b>{q}</b><br>{ans}</div>", unsafe_allow_html=True)

    with st.expander("Investment snapshot (download for the presentation or prospectus)"):
        snap = snapshot_md(s, r, t, summary)
        st.markdown(snap)
        st.download_button("Download snapshot (.md)", snap, "balanceinvest_snapshot.md", "text/markdown")

    U.academic_note(
        f"Sample size T = {len(r.returns)} months. Annualization: mean × 12, std × √12. "
        f"Reference VIX = {r.vix_ref:.2f} (mean of {C.VIX_REF_START[:4]}–{C.VIX_REF_END[:4]} monthly signals). "
        "Wealth index starts at 1 at the month-end preceding the first return; trading costs are deducted "
        "in the month in which the trade happens; initial purchase cost is ignored for both portfolios.")


def snapshot_md(s, r, t, summary):
    f = lambda k, c: (U.num(t.loc[k, c]) if k in ("Sharpe ratio", "Beta", "Value of $1 at end",
                                                   "Information ratio (tracking error)") else U.pct(t.loc[k, c]))
    keys = ["Average return (ann.)", "Geometric return (CAGR)", "Volatility (ann.)", "Sharpe ratio",
            "Max drawdown", "Value of $1 at end", "Alpha (ann.)", "Beta", "Information ratio (tracking error)"]
    lines = ["# BalanceInvest — investment snapshot", "",
             f"*{C.COURSE} · Group {C.GROUP}*  ", f"*Scenario: {'official base case' if s.is_official() else s.describe()}*", "",
             "**Strategy.** SPY/IEI portfolio; month-end SPY weight = clip(base × VIX_ref / VIX_signal, min, max), "
             "VIX signal = close one trading day before month-end, held during the next month.", "",
             f"**Assumptions.** Base {s.base:.0%}, limits {s.w_min:.0%}–{s.w_max:.0%}, {s.cost_bps:g} bp per unit traded, "
             f"sample {pd.Timestamp(s.start):%b %Y}–{pd.Timestamp(s.end):%b %Y} ({len(r.returns)} months), "
             f"reference VIX {r.vix_ref:.2f}.", "",
             "| Measure | Strategy | Benchmark 40/60 |", "|---|---:|---:|"]
    lines += [f"| {k} | {f(k, C.STRATEGY)} | {f(k, C.BENCHMARK)} |" for k in keys]
    lines += ["", "**Findings.**"] + [f"- *{q}* {a}" for q, a in summary.items()]
    lines += ["", "*Historical, nominal, before taxes. Educational project; not investment advice.*"]
    return "\n".join(lines)
