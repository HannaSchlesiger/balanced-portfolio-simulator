"""Risk Analytics: drawdowns, crises and stress episodes; robustness and costs in a second tab."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import metrics as M
from src.data import DataError
from views import common as U
from views import robustness_page, ui

S, B = C.STRATEGY, C.BENCHMARK
PAIR = [S, B]
# stress windows defined for this app (the crisis-year view uses calendar years 2008, 2020, 2022)
APP_EPISODES = {
    "Global Financial Crisis": ("2007-11", "2009-02"),
    "COVID-19 shock": ("2020-02", "2020-03"),
    "2022 inflation & rate shock": ("2022-01", "2022-09"),
}


def render():
    s = U.checked_scenario()
    r = U.run(s)
    t = U.perf_table(s)
    ui.page_title("Risk Analytics", "The strategy is built to manage losses, not to maximise return. This is where it is tested.",
                  ui.scenario_chip(s.is_official(), s.describe()))
    tab_risk, tab_rob = st.tabs(["Drawdowns & crises", "Robustness & transaction costs"])
    with tab_risk:
        risk_tab(s, r, t)
    with tab_rob:
        robustness_page.render_body(s)


def crisis_periods():
    """Selectable crisis periods: calendar years and the app-defined stress windows (inclusive months)."""
    out = {f"{y} (calendar year)": (f"{y}-01", f"{y}-12") for y in (2008, 2020, 2022)}
    for name, (a, b) in APP_EPISODES.items():
        out[f"{name} ({pd.Timestamp(a):%b %Y} – {pd.Timestamp(b):%b %Y})"] = (a, b)
    return out


def crisis_explorer(r):
    """Pick one crisis period and compare strategy and benchmark month by month within it."""
    with ui.card("explorer"):
        ui.card_header("Crisis explorer", "Select a period to see how the strategy and the 40/60 benchmark behaved inside it")
        idx = r.returns.index
        avail = {k: v for k, v in crisis_periods().items()
                 if pd.Timestamp(v[0]) >= idx[0] and pd.Timestamp(v[1]) <= idx[-1]}
        if not avail:
            st.caption("No crisis period lies fully inside the selected sample.")
            return
        choice = st.segmented_control("Crisis period", list(avail), default=list(avail)[0], key="crisis_pick",
                                      label_visibility="collapsed") or list(avail)[0]
        a, b = avail[choice]
        seg = r.returns.loc[a:b]
        initial = st.session_state.initial
        w = (1 + seg).cumprod()
        anchor = seg.index[0] - pd.offsets.MonthBegin()
        w = pd.concat([pd.DataFrame(1.0, index=[anchor], columns=w.columns), w])
        ret = w.iloc[-1] - 1
        dd = (w / w.cummax() - 1).min()
        diff = ret[S] - ret[B]
        ui.kpi_row([
            dict(label="Strategy return", value=ui.pct(ret[S], 1), sub=f"{ui.usd(initial * (1 + ret[S]))} from {ui.usd(initial)}"),
            dict(label="Benchmark 40/60 return", value=ui.pct(ret[B], 1), sub=f"{ui.usd(initial * (1 + ret[B]))} from {ui.usd(initial)}"),
            dict(label="Difference", value=ui.pp(diff, 1), good=None if abs(diff) < 1e-12 else diff > 0,
                 delta="strategy ahead" if diff > 0 else "strategy behind",
                 sub=f"{'+' if diff >= 0 else '−'}{ui.usd(abs(initial * diff))} on {ui.usd(initial)}"),
            dict(label="Worst drawdown in period", value=ui.pct(dd[S], 1),
                 delta=ui.pp(dd[S] - dd[B], 1), good=None if abs(dd[S] - dd[B]) < 1e-12 else dd[S] > dd[B],
                 sub=f"Benchmark {ui.pct(dd[B], 1)}"),
            dict(label="Average SPY weight held", value=f"{r.w_held.loc[a:b].mean():.0%}",
                 sub=f"range {r.w_held.loc[a:b].min():.0%}–{r.w_held.loc[a:b].max():.0%} · benchmark 40%"),
        ])
        c1, c2 = st.columns([1.6, 1])
        with c1:
            CH.lines(w * initial, None, "$,.0f", key="crisis_path", height=250)
        with c2:
            wt = pd.DataFrame({S: r.w_held.loc[a:b], B: pd.Series(C.W_BASE, index=seg.index)})
            fig = CH.lines(wt, None, ".0%", height=250)
            fig.update_traces(line_shape="hv")
            fig.update_yaxes(range=[0, 1])
            CH.show(fig, "crisis_weights_sel")
        st.caption(f"Value of {ui.usd(initial)} invested at the month-end before {pd.Timestamp(a):%b %Y}, net of costs (left), "
                   "and the SPY weight held each month (right). Calendar years follow the crisis-year view; the other "
                   "windows are defined for this app.")


def risk_tab(s, r, t):
    g = lambda k, c=S: t.loc[k, c]
    ui.kpi_row([
        dict(label="Maximum drawdown", value=ui.pct(g("Max drawdown")), delta=ui.pp(g("Max drawdown") - g("Max drawdown", B)),
             good=g("Max drawdown") >= g("Max drawdown", B), sub=f"Benchmark {ui.pct(g('Max drawdown', B))}"),
        dict(label="Volatility p.a.", value=ui.pct(g("Volatility (ann.)")),
             delta=ui.pp(g("Volatility (ann.)") - g("Volatility (ann.)", B)),
             good=g("Volatility (ann.)") <= g("Volatility (ann.)", B), sub=f"Benchmark {ui.pct(g('Volatility (ann.)', B))}"),
        dict(label="Beta vs 40/60", value=ui.num(g("Beta"), 2), sub="not annualized"),
        dict(label="Sharpe ratio", value=ui.num(g("Sharpe ratio")), delta=ui.num(g("Sharpe ratio") - g("Sharpe ratio", B), sign=True),
             good=g("Sharpe ratio") >= g("Sharpe ratio", B), sub=f"Benchmark {ui.num(g('Sharpe ratio', B))}"),
        dict(label="Tracking error p.a.", value=ui.pct(g("Tracking error (ann.)")), sub="vs 40/60 benchmark"),
    ])

    with ui.card("under"):
        ui.card_header("Drawdown comparison", "Decline from the previous peak on month-end values; the starting $1 is the first peak")
        dd = M.drawdown_series(r.wealth[PAIR])
        fig = go.Figure()
        for n in (B, S):
            fig.add_scatter(x=dd.index, y=dd[n], name=n, mode="lines",
                            line=dict(color=CH.color(n), width=CH.WIDTH[n], dash=CH.dash(n)),
                            fill="tozeroy" if n == S else None, fillcolor="rgba(220,38,38,0.06)",
                            hovertemplate="%{y:.1%}<extra>" + n + "</extra>")
        CH.layout(fig, None, ".0%", height=300)
        CH.show(fig, "underwater")

    a, b = st.columns(2)
    for col, n in zip((a, b), PAIR):
        with col, ui.card(f"ep-{n[:3]}"):
            ui.card_header(f"{n}: deepest drawdowns", "Month-end of the labelled month")
            ep = M.drawdown_episodes(r.wealth[n], top=3)
            if ep.empty:
                st.caption("No drawdown in this sample.")
                continue
            view = pd.DataFrame({
                "Peak": ep["Peak"].map(lambda d: f"{d:%b %Y}").values,
                "Trough": ep["Trough"].map(lambda d: f"{d:%b %Y}").values,
                "Recovered": ep["Recovery"].map(lambda d: f"{d:%b %Y}" if pd.notna(d) else "not yet").values,
                "Down / recover (months)": [f"{int(x)} / {'—' if pd.isna(y) else int(y)}"
                                            for x, y in zip(ep["Months peak→trough"], ep["Months to recover"])],
            }, index=[f"<span class='neg'>{x:.2%}</span>" for x in ep["Depth"]])
            ui.table(view, right=["Down / recover (months)"], first_label="Depth")

    yearly = M.calendar_returns(r.returns)
    a, b = st.columns(2)
    with a, ui.card("crisis"):
        ui.card_header("Crisis years", "Calendar-year returns")
        crisis = [y for y in (2008, 2020, 2022) if y in yearly.index]
        if crisis:
            v = yearly.loc[crisis]
            view = pd.DataFrame({
                "Strategy": [ui.signed(x, ui.pct(x, 1)) for x in v[S]],
                "Benchmark": [ui.signed(x, ui.pct(x, 1)) for x in v[B]],
                "Difference": [ui.signed(x, ui.pp(x, 1)) for x in v[S] - v[B]],
                "SPY": [ui.pct(x, 1) for x in v[C.MARKET]],
                "Avg. equity": [f"{r.w_held[str(y)].mean():.0%}" for y in crisis]}, index=[str(y) for y in crisis])
            ui.table(view, first_label="Year")
            fig = CH.bars(v[[S, B]].set_axis([str(y) for y in crisis]), None, ".0%", height=200)
            CH.show(fig, "crisis_bars")
        else:
            st.caption("None of 2008, 2020 or 2022 is in the selected sample.")
    with b, ui.card("episodes"):
        ui.card_header("Stress episodes", "Windows defined for this app; start and end months inclusive")
        rows = {}
        for name, (x, y) in APP_EPISODES.items():
            months = pd.date_range(x, y, freq="MS")
            if not set(months).issubset(set(r.returns.index)):
                continue
            seg = r.returns.loc[x:y]
            w = (1 + seg).cumprod()
            dd_seg = (w / w.cummax().clip(lower=1) - 1).min()
            ret = w.iloc[-1] - 1
            rows[f"{name}<div class='m' style='font-size:11.5px'>{pd.Timestamp(x):%b %Y} – {pd.Timestamp(y):%b %Y}</div>"] = {
                "Strategy": ui.signed(ret[S], ui.pct(ret[S], 1)), "Benchmark": ui.signed(ret[B], ui.pct(ret[B], 1)),
                "Difference": ui.signed(ret[S] - ret[B], ui.pp(ret[S] - ret[B], 1)),
                "Max DD": f"{ui.pct(dd_seg[S], 1)} / {ui.pct(dd_seg[B], 1)}",
                "Avg. equity": f"{r.w_held.loc[x:y].mean():.0%}"}
        if rows:
            ui.table(pd.DataFrame(rows).T, first_label="Episode")
            st.caption("Max DD = worst drawdown inside the window, strategy / benchmark.")
        else:
            st.caption("No stress window lies fully inside the selected sample.")

    crisis_explorer(r)

    with ui.card("expo"):
        ui.card_header("Equity exposure through the crises", "SPY weight held; shaded = stress windows")
        w = pd.DataFrame({S: r.w_held, B: pd.Series(C.W_BASE, index=r.w_held.index)})
        fig = CH.lines(w, None, ".0%", height=220)
        fig.update_traces(line_shape="hv")
        for x, y in APP_EPISODES.values():
            fig.add_vrect(x0=pd.Timestamp(x), x1=pd.Timestamp(y) + pd.offsets.MonthEnd(), fillcolor="#171717",
                          opacity=0.04, line_width=0)
        CH.show(fig, "crisis_weights")

    with ui.card("daily"):
        ui.card_header("Intramonth drawdowns", "Daily values rebuilt with the same monthly weights (no daily rebalancing) "
                                               "and the same month-end costs")
        if st.button("Compute daily drawdowns", key="daily_btn") or st.session_state.get("daily_done"):
            st.session_state["daily_done"] = True
            try:
                daily = U.daily_paths(**s.as_dict())
            except DataError as exc:
                st.error(str(exc))
            else:
                ddd = daily / daily.cummax().clip(lower=1) - 1
                view = pd.DataFrame({n: {"Max drawdown, month-end": ui.pct(M.max_drawdown(r.returns[n])),
                                         "Max drawdown, daily": ui.pct(ddd[n].min()),
                                         "Date of the daily low": f"{ddd[n].idxmin():%d %b %Y}",
                                         "Check: daily path ends at": f"{daily[n].iloc[-1]:.3f} (monthly {r.wealth[n].iloc[-1]:.3f})"}
                                     for n in PAIR})
                ui.table(view, first_label="")
                CH.lines(ddd, None, ".0%", key="daily_dd", height=220)

    y22 = (f" In this sample, 2022 returned {yearly.loc[2022, S]:.1%} for the strategy and "
           f"{yearly.loc[2022, B]:.1%} for the benchmark.") if 2022 in yearly.index else ""
    with st.expander("When the strategy helps, and when it does not"):
        st.markdown(
            "- **Cutting equity can help** in persistent sell-offs: VIX rises quickly, so the rule reduces stocks in the "
            "months after a shock begins (2008).\n"
            "- **It can miss rebounds:** VIX peaks near market bottoms, so equity is lowest just before sharp recoveries "
            "(2009, April 2020).\n"
            f"- **Treasuries can fail:** when rising rates hit stocks and bonds together, IEI gives no shelter.{y22}\n"
            "- **No guarantee:** the rule acts only at month-end; a crash within a month, or a crisis unlike 2008–2022, "
            "can cause larger losses than anything in this backtest.")

    U.academic_note(
        r"Monthly drawdown $DD_t = W_t / \max(1, \max_{s\le t} W_s) - 1$. Daily values: within month *t*, "
        r"$V_{t-1}[w\prod(1+r^{SPY}) + (1-w)\prod(1+r^{IEI})]$, then $\times(1-c\cdot TO_t)$ at month-end; "
        "the daily path must end at the monthly wealth (shown as a check).")
