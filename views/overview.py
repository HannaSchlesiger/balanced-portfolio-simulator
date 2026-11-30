"""Overview: the whole investment proposition on one screen."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from src import metrics as M
from src.portfolio import select_signal
from views import common as U
from views import ui

S, B = C.STRATEGY, C.BENCHMARK


def render():
    s = U.checked_scenario()
    r = U.run(s)
    t = U.perf_table(s)
    d = U.market()
    initial = st.session_state.initial
    wealth = r.wealth

    head_l, head_r = st.columns([3, 2], vertical_alignment="bottom")
    with head_l:
        ui.page_title("Portfolio overview",
                      "Volatility-managed 40/60 · SPY and IEI · for risk-averse US investors approaching retirement")
    with head_r:
        ui.html(f"<div style='text-align:right'>{ui.scenario_chip(s.is_official(), s.describe())}</div>")

    # ------------------------------------------------------------------ row 1: KPIs
    g = lambda k, c=S: t.loc[k, c]
    fv_s, fv_b = initial * g("Value of $1 at end"), initial * g("Value of $1 at end", B)
    ui.kpi_row([
        dict(label="Final portfolio value", value=ui.usd(fv_s), delta=f"{'+' if fv_s >= fv_b else '−'}{ui.usd(abs(fv_s - fv_b))}",
             good=fv_s >= fv_b, sub=f"Benchmark {ui.usd(fv_b)}",
             tip=f"{ui.usd(initial)} invested at the {wealth.index[0]:%b %Y} month-end, net of trading costs."),
        dict(label="Annualized return (CAGR)", value=ui.pct(g("Geometric return (CAGR)")),
             delta=ui.pp(g("Geometric return (CAGR)") - g("Geometric return (CAGR)", B)),
             good=g("Geometric return (CAGR)") >= g("Geometric return (CAGR)", B),
             sub=f"Arithmetic {ui.pct(g('Average return (ann.)'))}",
             tip="CAGR = compound growth rate actually earned. Arithmetic = 12 × mean monthly return."),
        dict(label="Annualized volatility", value=ui.pct(g("Volatility (ann.)")),
             delta=ui.pp(g("Volatility (ann.)") - g("Volatility (ann.)", B)),
             good=g("Volatility (ann.)") <= g("Volatility (ann.)", B), sub=f"Benchmark {ui.pct(g('Volatility (ann.)', B))}",
             tip="√12 × standard deviation of monthly returns. Lower is better for this client."),
        dict(label="Sharpe ratio", value=ui.num(g("Sharpe ratio")),
             delta=ui.num(g("Sharpe ratio") - g("Sharpe ratio", B), sign=True),
             good=g("Sharpe ratio") >= g("Sharpe ratio", B), sub=f"Benchmark {ui.num(g('Sharpe ratio', B))}",
             tip="Annualized excess return over 3-month T-bills ÷ annualized volatility of excess returns."),
        dict(label="Maximum drawdown", value=ui.pct(g("Max drawdown")),
             delta=ui.pp(g("Max drawdown") - g("Max drawdown", B)),
             good=g("Max drawdown") >= g("Max drawdown", B), sub=f"Benchmark {ui.pct(g('Max drawdown', B))}",
             tip="Largest fall from a previous peak on month-end values. A smaller loss is better."),
    ])

    # ------------------------------------------------------------------ row 2: performance + holdings
    left, right = st.columns([2, 1])
    with left, ui.card("perf"):
        tot_s, tot_b = wealth[S].iloc[-1] - 1, wealth[B].iloc[-1] - 1
        ui.card_header("Performance vs. benchmark",
                       f"Net of trading costs · {wealth.index[0]:%b %Y} – {wealth.index[-1]:%b %Y}",
                       pills=[f"Alpha <b>{ui.pct(g('Alpha (ann.)'), sign=True)}</b> p.a.",
                              f"Sharpe <b>{ui.num(g('Sharpe ratio'))}</b>"])
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(
                f"<div class='bi-legend'><span><i style='border-top:2px solid {CH.INK}'></i>Strategy"
                f"<b>{ui.pct(tot_s, 1, sign=True)}</b></span><span><i style='border-top:2px dashed {CH.FAINT}'></i>"
                f"Benchmark 40/60<b>{ui.pct(tot_b, 1, sign=True)}</b></span></div>", unsafe_allow_html=True)
            st.space("stretch")
            view = st.segmented_control("View", ["Growth of $1", "Value (USD)"], default="Growth of $1",
                                        key="ov_view", label_visibility="collapsed")
            scale = st.segmented_control("Scale", ["Linear", "Log"], default="Linear", key="ov_scale",
                                         label_visibility="collapsed")
        show_spy = st.session_state.get("ov_spy", False)
        cols = [S, B] + ([C.MARKET] if show_spy else [])
        frame = wealth[cols] * (initial if view == "Value (USD)" else 1)
        fmt = "$,.0f" if view == "Value (USD)" else ".2f"
        fig = CH.lines(frame, None, fmt, height=292, log=(scale == "Log"), legend=False)
        CH.show(fig, "ov_wealth")
        st.toggle("Show SPY (context only)", key="ov_spy")

    with right, ui.card("hold"):
        last = pd.Timestamp(s.end)
        last_day = d.vix_daily.loc[f"{last:%Y-%m}"].index[-1]
        w_now = float(r.w_target.iloc[-1])
        ui.card_header("Portfolio holdings", f"Target set at the {last_day:%d %b %Y} close")
        rows = [("SPY", "SPDR S&P 500 ETF", "US equities", w_now, C.W_BASE),
                ("IEI", "iShares 3–7 Year Treasury", "US Treasury bonds", 1 - w_now, 1 - C.W_BASE)]
        body = "".join(
            f"<tr><td><div class='bi-asset'><span class='bi-tk'>{tk}</span><div><div class='n'>{tk}</div>"
            f"<div class='d'>{cls}</div></div></div></td>"
            f"<td class='r'>{w:.1%}<div style='margin-top:5px'>{ui.bar(w)}</div></td>"
            f"<td class='r m'>{wb:.0%}<div style='margin-top:5px'>{ui.bar(wb, grey=True)}</div></td></tr>"
            for tk, name, cls, w, wb in rows)
        ui.html("<table class='bi-table'><thead><tr><th>Asset</th><th class='r'>Portfolio</th>"
                f"<th class='r'>Benchmark</th></tr></thead><tbody>{body}</tbody></table>")
        sig_now = float(select_signal(d, s.signal).loc[last])
        ui.rows([
            ("VIX signal", f"observed before the {last_day:%d %b %Y} close", f"{sig_now:.2f}",
             f"reference {r.vix_ref:.2f}"),
            ("Average equity exposure", f"{pd.Timestamp(s.start):%b %Y} – {last:%b %Y}", ui.pct(r.w_held.mean(), 1),
             f"benchmark {C.W_BASE:.0%}"),
            ("Rebalancing", "both portfolios", "Monthly", "last close of month"),
        ])
        st.caption("Historical backtest data, not live market prices.")

    # ------------------------------------------------------------------ row 3: allocation, risk, intelligence
    a, b, c = st.columns(3)
    with a, ui.card("alloc"):
        ui.card_header("Allocation", "SPY weight held each month")
        ui.html(f"<div style='display:flex;align-items:baseline;gap:10px'><span class='bi-big'>{w_now:.1%}</span>"
                f"<span style='font-size:12px;color:{ui.MUTED}'>equity · next month's target</span></div>")
        CH.area(r.w_held.rename("SPY weight"), key="ov_alloc", height=205, ref=C.W_BASE)
        ui.html(f"<div class='bi-mini'><span>SPY<b>{w_now:.1%}</b></span><span>IEI<b>{1 - w_now:.1%}</b></span>"
                f"<span>Limits<b>{s.w_min:.0%}–{s.w_max:.0%}</b></span><span>Benchmark<b>{C.W_BASE:.0%} / "
                f"{1 - C.W_BASE:.0%}</b></span></div>")
    with b, ui.card("risk"):
        ui.card_header("Risk dashboard", "Strategy · benchmark 40/60 below")
        to = r.turnover
        ui.rows([
            ("Maximum drawdown", "month-end values", ui.pct(g("Max drawdown")), ui.pct(g("Max drawdown", B))),
            ("Annualized volatility", None, ui.pct(g("Volatility (ann.)")), ui.pct(g("Volatility (ann.)", B))),
            ("Beta", "vs 40/60, not annualized", ui.num(g("Beta"), 2), "1.00"),
            ("Tracking error", "annualized", ui.pct(g("Tracking error (ann.)")), "—"),
            ("Information ratio", "tracking-error version",
             ui.signed(g("Information ratio (tracking error)"), ui.num(g("Information ratio (tracking error)"), 3, True)), "—"),
            ("Turnover", "two-sided, per year", f"{12 * to[S].mean():.0%}", f"{12 * to[B].mean():.0%}"),
        ])
    with c, ui.card("intel"):
        ui.card_header("Investment intelligence", "Generated from this backtest")
        yearly = M.calendar_returns(r.returns)
        _, be, *_ = U.robustness(**s.as_dict())
        ins = I.insights(t, yearly, r.w_held, s.w_min, s.w_max, r.turnover, s.cost_bps, be)
        ui.insights(ins[:3])

    # ------------------------------------------------------------------ row 4: history of risk
    a, b = st.columns(2)
    with a, ui.card("dd"):
        ui.card_header("Drawdown history", "Decline from the previous peak, month-end values")
        dd = M.drawdown_series(wealth[[S, B]])
        fig = go.Figure()
        for n in (B, S):
            fig.add_scatter(x=dd.index, y=dd[n], name=n, mode="lines",
                            line=dict(color=CH.color(n), width=CH.WIDTH[n], dash=CH.dash(n)),
                            fill="tozeroy" if n == S else None, fillcolor="rgba(220,38,38,0.06)",
                            hovertemplate="%{y:.1%}<extra>" + n + "</extra>")
        CH.layout(fig, None, ".0%", height=240)
        CH.show(fig, "ov_dd")
    with b, ui.card("crisis"):
        ui.card_header("Crisis years", "Calendar-year returns in the main stress episodes")
        crisis = [y for y in (2008, 2020, 2022) if y in yearly.index]
        if crisis:
            frame = yearly.loc[crisis, [S, B, C.MARKET]]
            fig = CH.bars(frame.set_axis([str(y) for y in crisis]), None, ".1%", height=240)
            fig.update_traces(texttemplate="%{y:.1%}", textposition="outside", textfont=dict(size=10.5, color=CH.MUTED),
                              cliponaxis=False)
            fig.update_yaxes(showticklabels=False, showgrid=False)
            CH.show(fig, "ov_crisis")
        else:
            st.caption("None of the crisis years 2008, 2020 or 2022 is inside the selected sample.")

    # ------------------------------------------------------------------ summary + export
    with st.expander("More insights, investment summary and downloadable snapshot"):
        ui.insights(ins[3:])
        summary = I.overview_summary(t)
        for q, ans in summary.items():
            ui.html(f"<div class='bi-ins'><div class='c'>{q}</div><div class='b' style='color:{ui.INK}'>{ans}</div></div>")
        st.download_button("Download snapshot (.md)", snapshot_md(s, r, t, summary), "balanceinvest_snapshot.md",
                           "text/markdown")

    U.academic_note(
        f"Sample T = {len(r.returns)} months. Annualization: mean × 12, std × √12. Reference VIX = {r.vix_ref:.2f} "
        f"(mean of {C.VIX_REF_START[:4]}–{C.VIX_REF_END[:4]} monthly signals). Wealth starts at 1 at the month-end "
        "before the first return; costs are charged in the month of the trade; the initial purchase is ignored for "
        "both portfolios. Holdings show the target decided at the last month-end of the sample.")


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
