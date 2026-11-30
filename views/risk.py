"""Page 4 - Risk & Crisis Analysis."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import metrics as M
from src.data import DataError
from views import common as U

PAIR = [C.STRATEGY, C.BENCHMARK]
# Episodes defined for the app (NOT in the notebook, which uses the calendar years 2008, 2020, 2022)
APP_EPISODES = {
    "Global Financial Crisis (Nov 2007 – Feb 2009)": ("2007-11", "2009-02"),
    "COVID-19 shock (Feb – Mar 2020)": ("2020-02", "2020-03"),
    "2022 inflation & rate shock (Jan – Sep 2022)": ("2022-01", "2022-09"),
}


def render():
    s = U.checked_scenario()
    r = U.run(s)
    U.page_header("Risk & Crisis Analysis",
                  "The strategy is built to manage losses, not to maximise return. This is where it is tested.")
    U.scenario_banner(s)

    st.markdown("## Drawdowns (month-end values)")
    dd = M.drawdown_series(r.wealth[PAIR])
    fig = go.Figure()
    for n in PAIR:
        fig.add_scatter(x=dd.index, y=dd[n], name=n, mode="lines",
                        line=dict(color=CH.color(n), width=CH.WIDTH[n]),
                        fill="tozeroy" if n == C.STRATEGY else None,
                        fillcolor="rgba(15,124,122,0.10)", hovertemplate="%{y:.1%}<extra>" + n + "</extra>")
    CH.layout(fig, "Decline from previous peak", ".0%", height=360)
    CH.show(fig, "underwater")
    st.caption("Drawdowns are negative numbers (−16% = 16% below the previous peak). The starting $1 is the first peak.")

    k = st.columns(2)
    for col, n in zip(k, PAIR):
        ep = M.drawdown_episodes(r.wealth[n], top=3)
        with col:
            st.markdown(f"**{n}: deepest episodes**")
            if ep.empty:
                st.write("No drawdown in this sample.")
                continue
            view = pd.DataFrame({
                "Depth": ep["Depth"].map(lambda x: f"{x:.2%}"),
                "Peak": ep["Peak"].map(lambda d: f"{d:%b %Y}"),
                "Trough": ep["Trough"].map(lambda d: f"{d:%b %Y}"),
                "Recovered": ep["Recovery"].map(lambda d: f"{d:%b %Y}" if pd.notna(d) else "not yet"),
                "Months down": ep["Months peak→trough"],
                "Months to recover": ep["Months to recover"].map(lambda m: "—" if pd.isna(m) else str(int(m))),
            })
            st.dataframe(view, hide_index=True, width="stretch")
    st.caption("Dates are month-end values of the labelled month. 'Recovered' = first month-end back at the old peak.")

    with st.expander("Drawdowns on daily values (notebook Section 6.3)", expanded=False):
        st.markdown("Month-end values miss lows *within* a month. Here both portfolios are rebuilt day by day with "
                    "the **same monthly weights** (buy-and-hold inside the month, no daily rebalancing) and the "
                    "same month-end costs.")
        if st.button("Compute daily drawdowns", key="daily_btn") or st.session_state.get("daily_done"):
            st.session_state["daily_done"] = True
            try:
                daily = U.daily_paths(**s.as_dict())
            except DataError as exc:
                st.error(str(exc))
            else:
                ddd = daily / daily.cummax().clip(lower=1) - 1
                rows = {}
                for n in PAIR:
                    rows[n] = {"Max drawdown, month-end values": U.pct(M.max_drawdown(r.returns[n])),
                               "Max drawdown, daily values": U.pct(ddd[n].min()),
                               "Date of the daily low": f"{ddd[n].idxmin():%d %b %Y}",
                               "Daily path ends at (check = monthly)": f"{daily[n].iloc[-1]:.3f} vs "
                                                                       f"{r.wealth[n].iloc[-1]:.3f}"}
                st.dataframe(pd.DataFrame(rows), width="stretch")
                CH.lines(ddd, "Daily drawdown", ".0%", key="daily_dd", height=300)

    st.markdown("## Crisis years (notebook Section 5.4)")
    yearly = M.calendar_returns(r.returns)
    crisis = [y for y in (2008, 2020, 2022) if y in yearly.index]
    if crisis:
        view = yearly.loc[crisis].copy()
        out = pd.DataFrame({
            "Strategy": view[C.STRATEGY].map(U.pct), "Benchmark 40/60": view[C.BENCHMARK].map(U.pct),
            "Difference": (view[C.STRATEGY] - view[C.BENCHMARK]).map(lambda x: f"{x * 100:+.1f} pp"),
            "SPY": view[C.MARKET].map(U.pct), "Months": view["Months"],
            "Avg. SPY weight held": [f"{r.w_held[str(y)].mean():.0%}" for y in crisis]})
        out.index = [str(y) for y in crisis]
        st.dataframe(out, width="stretch")
        st.caption("Calendar-year returns, as in the notebook.")
    else:
        st.info("None of the notebook's crisis years (2008, 2020, 2022) is in the selected sample.")

    st.markdown("## Stress episodes (defined for this app)")
    st.caption("These windows are **not** part of the notebook; they are added here to isolate the stress months. "
               "Start and end months are inclusive.")
    rows = {}
    for name, (a, b) in APP_EPISODES.items():
        months = pd.date_range(a, b, freq="MS")
        if not set(months).issubset(set(r.returns.index)):
            continue
        seg = r.returns.loc[a:b]
        wealth = (1 + seg).cumprod()
        dd_seg = (wealth / wealth.cummax().clip(lower=1) - 1).min()
        ret = wealth.iloc[-1] - 1
        rows[name] = {"Strategy": U.pct(ret[C.STRATEGY]), "Benchmark 40/60": U.pct(ret[C.BENCHMARK]),
                      "Difference": f"{(ret[C.STRATEGY] - ret[C.BENCHMARK]) * 100:+.1f} pp",
                      "SPY": U.pct(ret[C.MARKET]),
                      "Strategy max DD in window": U.pct(dd_seg[C.STRATEGY]),
                      "Benchmark max DD in window": U.pct(dd_seg[C.BENCHMARK]),
                      "Avg. SPY weight held": f"{r.w_held.loc[a:b].mean():.0%}"}
    if rows:
        st.dataframe(pd.DataFrame(rows).T, width="stretch")
    else:
        st.info("No app-defined episode lies fully inside the selected sample.")

    st.markdown("## Equity exposure through the crises")
    w = pd.DataFrame({C.STRATEGY: r.w_held, C.BENCHMARK: pd.Series(C.W_BASE, index=r.w_held.index)})
    fig = CH.lines(w, "SPY weight held", ".0%", height=280)
    fig.update_traces(line_shape="hv")
    for _, (a, b) in APP_EPISODES.items():
        fig.add_vrect(x0=pd.Timestamp(a), x1=pd.Timestamp(b) + pd.offsets.MonthEnd(), fillcolor="#B42318",
                      opacity=0.06, line_width=0)
    CH.show(fig, "crisis_weights")

    st.markdown("## What the evidence says")
    c1, c2 = st.columns(2)
    c1.markdown(
        "**Why cutting equity can help.** VIX rises quickly when markets fall, so the rule cuts stocks in the "
        "months after a shock begins. In slow, persistent bear markets (2008) this limits further losses.\n\n"
        "**Why it can miss rebounds.** VIX is highest near market bottoms. The strategy therefore holds the "
        "least equity just before sharp recoveries (2009, April 2020) and lags the benchmark in those years.")
    y22 = (f" In this sample, 2022 returned {yearly.loc[2022, C.STRATEGY]:.1%} for the strategy and "
           f"{yearly.loc[2022, C.BENCHMARK]:.1%} for the benchmark.") if 2022 in yearly.index else ""
    c2.markdown(
        "**When Treasuries fail.** In 2022 rising rates hit stocks and bonds at the same time. Moving from SPY to "
        f"IEI gives no shelter when IEI also falls.{y22}\n\n"
        "**No guarantee.** The rule reacts to VIX at month-end only. A crash that happens within a month, or a "
        "crisis unlike 2008–2022, can produce losses larger than anything in this backtest.")

    U.academic_note(
        "Monthly drawdown: $DD_t = W_t / \\max(1, \\max_{s\\le t} W_s) - 1$ on month-end wealth. Daily drawdowns use "
        "`daily_wealth()`: within month *t*, value = $V_{t-1}[w\\prod(1+r^{SPY}) + (1-w)\\prod(1+r^{IEI})]$, then "
        "× (1 − c · turnover) at month-end. The daily path must end at the monthly wealth (shown as a check).")
