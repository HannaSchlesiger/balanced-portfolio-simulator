"""BalanceInvest, the interactive companion to the group's 40/60 backtest."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import assignment_model as model

COLORS = {model.STRATEGY: "#235CC8", model.BENCHMARK: "#168064", model.EQUITY: "#66768A"}
DEFAULTS = (model.COST_BPS, round(model.FLOOR * 100), round(model.CAP * 100))
SCENARIOS = {
    "Notebook defaults": DEFAULTS,
    "No trading costs": (0, DEFAULTS[1], DEFAULTS[2]),
    "Higher trading costs": (50, DEFAULTS[1], DEFAULTS[2]),
    "Narrower equity range": (DEFAULTS[0], 30, 50),
}
CHART_VIEWS = ("Growth", "Drawdown", "Calendar years")
PERCENT_ROWS = {
    "Annualized average return", "CAGR", "Annualized volatility", "Maximum drawdown",
    "Jensen’s alpha", "Annualized active return", "Annualized tracking error",
}


@st.cache_data(ttl=3600, show_spinner=False)
def market_data():
    return model.load_assignment_data()


def display(value, percentage=True):
    return (f"{value:.2%}" if percentage else f"{value:.3f}") if pd.notna(value) else "—"


def table(frame):
    rendered = frame.copy().astype(object)
    for row in frame.index:
        rendered.loc[row] = frame.loc[row].map(lambda value: display(value, row in PERCENT_ROWS))
    st.dataframe(rendered, width="stretch")


def chart(frame, key, y_title, percent=False, bars=False):
    fig = go.Figure()
    fmt = ".1%" if percent else ".3f"
    for name in frame:
        fields = dict(x=frame.index, y=frame[name], name=name, marker_color=COLORS.get(name),
                      hovertemplate="%{y:" + fmt + "}")
        if bars:
            fig.add_bar(**fields)
        else:
            fig.add_scatter(**fields, mode="lines",
                            line=dict(color=COLORS.get(name), width=3 if name == model.STRATEGY else 2,
                                      dash="dot" if name == model.EQUITY else "solid"))
    fig.update_layout(template="plotly_white", height=370, barmode="group", hovermode="x unified",
                      legend=dict(orientation="h", y=1.02), margin=dict(l=12, r=16, t=35, b=12),
                      yaxis_title=y_title, yaxis_tickformat=".0%" if percent else None,
                      paper_bgcolor="rgba(0,0,0,0)", font_color="#132845")
    if bars:
        fig.update_xaxes(type="category")
    st.plotly_chart(fig, key=key, width="stretch", config={"displaylogo": False})


def apply_scenario(settings):
    st.session_state.update(zip(("cost", "floor", "cap"), settings))


def scenario_controls():
    for key, value in zip(("cost", "floor", "cap"), DEFAULTS):
        st.session_state.setdefault(key, value)
    controls = st.columns(len(SCENARIOS))
    for column, (name, settings) in zip(controls, SCENARIOS.items()):
        column.button(name, on_click=apply_scenario, args=(settings,), width="stretch",
                      type="primary" if settings == active_settings() else "secondary")
    with st.expander("Fine-tune assumptions"):
        left, middle, right = st.columns(3)
        left.slider("Trading cost per dollar traded", 0, 100, format="%d bps", key="cost",
                    help="Charged on purchases and sales for both portfolios.")
        middle.slider("Minimum equity weight", 0, 40, step=5, format="%d%%", key="floor")
        right.slider("Maximum equity weight", 40, 100, step=5, format="%d%%", key="cap")
    return active_settings()


def active_settings():
    return st.session_state.cost, st.session_state.floor, st.session_state.cap


def comparison_cards(perf):
    strategy, benchmark = perf[model.STRATEGY], perf[model.BENCHMARK]
    metrics = [
        ("Growth of $1", "Ending wealth per $1", "${:.2f}"),
        ("Annual growth", "CAGR", "{:.1%}"),
        ("Deepest month-end loss", "Maximum drawdown", "{:.1%}"),
    ]
    for column, (title, key, formatter) in zip(st.columns(3), metrics):
        with column.container(border=True):
            st.metric(title, formatter.format(strategy[key]))
            st.caption(f"Fixed 40/60 · {formatter.format(benchmark[key])}")


def history_chart(returns, wealth):
    st.subheader("Explore the historical comparison")
    left, right = st.columns([3, 2])
    view = left.segmented_control("Chart view", CHART_VIEWS, default="Growth",
                                  label_visibility="collapsed") or "Growth"
    show_spy = right.toggle("Show SPY for context", value=False)
    columns = [model.STRATEGY, model.BENCHMARK] + ([model.EQUITY] if show_spy else [])
    wealth = wealth[columns]
    if view == "Growth":
        chart(wealth, "wealth", "Value of $1")
    elif view == "Drawdown":
        chart(wealth / wealth.cummax() - 1, "drawdown", "Decline from peak", percent=True)
    else:
        annual = (1 + returns[columns]).groupby(returns.index.year).prod() - 1
        chart(annual.set_axis(annual.index.astype(str)), "annual", "Return", percent=True, bars=True)
        st.caption("The first and last years show partial-year returns.")


def methodology(reference):
    st.subheader("Who the strategy is for")
    st.write("The strategy is designed for risk-averse U.S. investors with a long horizon who "
             "seek capital growth while limiting large losses. SPY supplies U.S. large-cap equity "
             "exposure. IEI holds intermediate-maturity U.S. Treasuries to dampen equity risk.")
    st.subheader("Allocation and execution")
    st.markdown(f"""
- At each month-end the target SPY weight is **40% × reference VIX ÷ observed VIX**, clipped to
  the chosen equity limits. IEI receives the rest. The pre-sample reference is **{reference:.2f}**
  and averages the 1990–2006 monthly signals.
- The signal is the VIX close from one trading day before the month's last VIX observation.
  The resulting weights apply to the **following** month's simple returns. Both portfolios
  rebalance monthly. The fixed benchmark targets 40% SPY and 60% IEI.
- Two-sided turnover equals twice the absolute change from the drifted SPY weight to the new
  target. The cost rate multiplies turnover and pre-trade month-end wealth. That charge
  reduces the current month's return. The SPY reference is the adjusted asset return series.
""")
    st.subheader("Sources and measurement")
    st.markdown("""
- [Yahoo Finance](https://finance.yahoo.com/) provides USD ETF closes adjusted for splits and distributions
  and daily VIX closes. The price sample runs from January 2007 to October 2026. The first return is February 2007.
- [FRED TB3MS](https://fred.stlouisfed.org/series/TB3MS) is the 3-month U.S. Treasury bill rate.
  As in the notebook, divide its annual percent quote by 100 and 12 to obtain monthly risk-free returns.
- Annualized average return uses 12 times the monthly mean. CAGR compounds using 12 months per year.
  Monthly sample volatilities use √12. Sharpe divides annualized mean excess return by annualized
  excess-return volatility. Drawdown measures the decline from the prior peak, including initial wealth.
- Beta is the slope of the monthly excess-return regression on the 40/60 benchmark. It is unannualized.
  Jensen’s alpha is 12 times the intercept. The regression information ratio divides that annualized
  alpha by annualized residual volatility. The tracking-error information ratio divides annualized
  arithmetic active return by annualized active-return volatility.
""")
    st.subheader("Risks and limitations")
    st.write("Two U.S. funds leave geographic and asset-class concentration. Treasuries carry interest-rate "
             "and inflation risk. VIX represents S&P 500 implied volatility and may react late to a shock. "
             "Month-end data can understate intramonth losses. The lagged rule and pre-sample calibration "
             "address signal look-ahead, while today's ETF choices can still introduce selection and survivorship "
             "bias. Historical adjustments may be revised. Taxes, implementation delays and trading frictions "
             "beyond the fee assumption are excluded. Past performance cannot predict future returns.")
    st.info("Educational group assignment. This is not personalized investment advice.")


def explain(perf, relative):
    a, b = perf[model.STRATEGY], perf[model.BENCHMARK]
    gap = a["CAGR"] - b["CAGR"]
    vol = a["Annualized volatility"] - b["Annualized volatility"]
    loss = abs(a["Maximum drawdown"]) - abs(b["Maximum drawdown"])
    st.write(f"Relative to fixed 40/60, the strategy’s CAGR differs by **{gap * 100:+.2f} percentage "
             f"points**, annualized volatility by **{vol * 100:+.2f} points**, and the size of its deepest "
             f"month-end drawdown by **{loss * 100:+.2f} points**. A negative drawdown-size difference "
             "means a shallower loss. Compare these figures together when judging the value of reducing risk.")
    st.markdown("""
- **Annualized average return** summarizes the typical monthly result on a yearly scale.
  **CAGR** is the constant yearly growth rate that would produce the **ending wealth per $1**.
- **Volatility** measures variability and **maximum drawdown** measures the deepest historical loss from a peak.
  The **Sharpe ratio** measures return above Treasury bills per unit of excess-return volatility.
- **Beta** measures sensitivity to the 40/60 benchmark. **Alpha** is the regression intercept after accounting for
  that sensitivity. The **alpha t-statistic** indicates how large the intercept is relative to its estimated noise
  under the notebook’s simple convention.
- **Active return** is the average gap versus 40/60 and **tracking error** measures how much that gap fluctuates.
  The **tracking-error information ratio** scales the realized gap by tracking error. The **regression information
  ratio** instead scales regression alpha by residual risk.
""")
    alpha, beta = relative["Jensen’s alpha"], relative["Beta"]
    ir = relative["Information ratio (tracking error)"]
    st.write(f"In this sample, benchmark beta is **{display(beta, False)}**, annualized alpha is "
             f"**{display(alpha)}**, and the tracking-error information ratio is **{display(ir, False)}**. "
             "These estimates depend on the chosen settings and sample, and alpha alone cannot establish skill.")


def main():
    st.set_page_config(page_title="BalanceInvest", layout="wide")
    st.title("BalanceInvest")
    st.markdown("A volatility-managed portfolio compared with a fixed 40% stocks / 60% Treasuries mix.")
    st.subheader("Try a scenario")
    cost, floor, cap = scenario_controls()
    name = next((name for name, settings in SCENARIOS.items() if settings == (cost, floor, cap)), "Custom")
    st.caption(f"**{name}** · {cost} bps trading cost · {floor}–{cap}% strategy equity range")
    try:
        with st.spinner("Loading ETF, VIX and Treasury bill data…"):
            inputs = market_data()
            returns, weights, _ = model.simulate(inputs, cost, floor / 100, cap / 100)
    except Exception:
        st.error("The historical data could not be loaded or validated. Please retry shortly.")
        return
    wealth = model.wealth_path(returns)
    perf = pd.DataFrame({name: model.performance(returns[name], inputs.risk_free) for name in returns})
    relative = model.relative_metrics(returns[model.STRATEGY], returns[model.BENCHMARK], inputs.risk_free)
    st.caption(f"{returns.index[0]:%b %Y} to {returns.index[-1]:%b %Y} · "
               f"{len(returns)} monthly returns · USD")
    comparison_cards(perf)
    performance_tab, risk_tab, allocation_tab, method_tab = st.tabs(
        ["Performance", "Risk & interpretation", "Allocation", "Methodology"])
    with performance_tab:
        history_chart(returns, wealth)
        with st.expander("All performance metrics"):
            table(perf)
    with risk_tab:
        st.subheader("How did the strategy compare?")
        explain(perf, relative)
        with st.expander("Benchmark-relative metrics"):
            table(pd.DataFrame({model.STRATEGY: relative}))
    with allocation_tab:
        st.subheader("Equity weight held each month")
        st.metric("Average strategy equity weight", display(weights.mean()))
        chart(pd.DataFrame({model.STRATEGY: weights, model.BENCHMARK: model.BASE}),
              "weights", "SPY weight", percent=True)
        st.write("As expected market volatility rises, the rule reduces the target exposure to SPY. "
                 "The remaining weight goes to IEI.")
    with method_tab:
        methodology(inputs.reference_vix)


if __name__ == "__main__":
    main()
