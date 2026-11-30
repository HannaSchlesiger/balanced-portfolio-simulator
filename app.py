"""BalanceInvest, the interactive companion to the group's 40/60 backtest."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import assignment_model as model

NAVY, TEAL, GRAY = "#102842", "#257A74", "#8493A4"
COLORS = {model.STRATEGY: NAVY, model.BENCHMARK: TEAL, model.EQUITY: GRAY}
PAIR = [model.STRATEGY, model.BENCHMARK]
DEFAULTS = {"initial": 10_000, "base": 40, "floor": 20, "cap": 60, "cost": model.COST_BPS}
PERCENT_METRICS = {
    "Annualized average return", "CAGR", "Annualized volatility", "Maximum drawdown",
    "Jensen’s alpha", "Annualized active return", "Annualized tracking error",
}
PAGES = ("Overview", "Strategy Explorer", "Portfolio Simulator",
         "Risk & Performance Analysis", "Methodology & Transparency")
VIX_PRESETS = {"Calm market": 12.0, "Normal market": 19.0, "Market stress": 30.0, "Market crisis": 55.0}
METRIC_LABELS = {
    "Annualized average return": "Annualized return",
    "CAGR": "Compound growth (CAGR)",
    "Annualized volatility": "Annualized volatility",
    "Sharpe ratio": "Sharpe ratio",
    "Maximum drawdown": "Maximum drawdown",
}
STYLES = """
<style>
.bi-brand {display:flex; gap:1rem; align-items:center; padding:.45rem 0 1.1rem;}
.bi-brand h1 {font-size:clamp(1.75rem, 4vw, 2.45rem); padding:0; line-height:1.15;}
.bi-brand p {margin:.3rem 0 0; color:#425B70; font-size:1rem;}
.bi-mark {display:flex; align-items:flex-end; justify-content:center; gap:4px; background:#102842;
          border-radius:11px; width:48px; height:48px; padding-bottom:13px; flex:0 0 48px;}
.bi-mark i {width:5px; height:11px; background:#fff; border-radius:1px;}
.bi-mark i:nth-child(2) {height:17px; background:#9AD4CA;}
.bi-mark i:nth-child(3) {height:22px; background:#65B4A8;}
.bi-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,155px),1fr));
          gap:.75rem; margin:.35rem 0 1rem;}
.bi-card {background:#F4F8F8; border:1px solid #D8E4E8; border-radius:11px; padding:.85rem;
          min-width:0; overflow-wrap:anywhere;}
.bi-card strong {display:block; font-size:clamp(1.1rem,2.2vw,1.65rem);
                font-variant-numeric:tabular-nums; line-height:1.2; margin:.4rem 0;}
.bi-card small {display:block; font-size:.8rem; color:#425B70; line-height:1.35;}
.bi-card .bi-diff {margin-top:.45rem; color:#102842;}
.bi-card h3 {font-size:.93rem; margin:0; padding:0; line-height:1.25;}
.bi-steps {list-style:none; padding:0; counter-reset:step;}
.bi-steps li::before {counter-increment:step; content:counter(step); display:block;
    color:#257A74; font-size:1.2rem; font-weight:700; margin-bottom:.4rem;}
</style>
"""
STRESS_PERIODS = {
    "Global financial crisis": ("2007-10-01", "2009-03-01"),
    "COVID-19 market shock": ("2020-02-01", "2020-03-01"),
    "2022 stock and bond downturn": ("2022-01-01", "2022-12-01"),
}


@st.cache_data(ttl=3600, show_spinner=False)
def market_data():
    return model.load_assignment_data()


@st.cache_data(max_entries=48, show_spinner=False)
def backtest(inputs, cost, floor, cap, base, start, end):
    return model.simulate(inputs, cost, floor, cap, base=base, start=start, end=end)


@st.cache_data(max_entries=12, show_spinner=False)
def scenarios(returns):
    return model.bootstrap(returns)


def display(value, fmt=".2%"):
    return format(value, fmt) if pd.notna(value) else "—"


def chart(fig, key, y_title=None, fmt=None, x_title=None, height=360):
    fig.update_layout(
        template="plotly_white", height=height, font_color=NAVY, hovermode="x unified",
        margin=dict(l=12, r=16, t=44, b=12), legend=dict(orientation="h", y=1.03),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title=x_title, yaxis_title=y_title, yaxis_tickformat=fmt,
        yaxis_gridcolor="#E6EDF1",
    )
    st.plotly_chart(fig, key=key, width="stretch", config={"displaylogo": False, "scrollZoom": False})


def comparison_chart(frame, key, axis, fmt=".2f", bars=False):
    fig = go.Figure()
    for name, series in frame.items():
        args = dict(x=series.index, y=series, name=name, marker_color=COLORS.get(name),
                    hovertemplate="%{y:" + fmt + "}")
        if bars:
            fig.add_bar(**args)
        else:
            fig.add_scatter(**args, mode="lines", line=dict(
                color=COLORS.get(name), width=3 if name == model.STRATEGY else 2,
            ))
    if bars:
        fig.update_layout(barmode="group", xaxis_type="category")
    chart(fig, key, axis, fmt)


def reset(start, end):
    st.session_state.update(DEFAULTS, start=start, end=end)


def controls(months):
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)
    st.session_state.setdefault("start", months[0])
    st.session_state.setdefault("end", months[-1])
    st.subheader("Set your backtest assumptions")
    left, middle, right = st.columns(3)
    left.number_input("Initial investment (USD)", min_value=1, max_value=100_000_000,
                      step=500, key="initial", help="Scales dollar values while percentage metrics stay the same.")
    middle.slider("Base equity weight", 0, 100, key="base",
                  help="The strategy’s SPY target when VIX equals its reference. The fixed benchmark stays at 40%.")
    right.slider("Trading cost", 0, 100, format="%d bps", key="cost",
                 help="Applied to purchases plus sales for both portfolios, at each month-end.")
    with st.expander("Equity limits and backtest period"):
        left, right = st.columns(2)
        left.slider("Minimum equity weight", 0, 100, step=1, key="floor")
        right.slider("Maximum equity weight", 0, 100, step=1, key="cap")
        left.selectbox("First return month", months, index=None, format_func=lambda d: d.strftime("%b %Y"),
                       key="start", help="The starting value is anchored at the preceding month-end.")
        right.selectbox("Last return month", months, index=None, format_func=lambda d: d.strftime("%b %Y"),
                        key="end")
    st.button("Restore notebook defaults", on_click=reset, args=(months[0], months[-1]))


def active_caption(start, end, months):
    s = st.session_state
    original = all(s[key] == value for key, value in DEFAULTS.items())
    label = "Notebook defaults" if original and start == months[0] and end == months[-1] else "Simulator settings"
    st.caption(f"**{label}** · {start:%b %Y}–{end:%b %Y} · {s.base}% base · {s.floor}–{s.cap}% equity limits · "
               f"{s.cost} bps trading cost")


def metric_table(perf):
    formatted = {
        label: values.map(lambda v: display(v, ".2%" if label in PERCENT_METRICS else ".3f"))
        for label, values in perf.items()
    }
    st.dataframe(pd.DataFrame(formatted).T, width="stretch")


def comparison_cards(perf, fields):
    strategy, benchmark = (perf.loc[name] for name in PAIR)
    cards = []
    for key, label in fields.items():
        fmt = {"Sharpe ratio": ".3f", "Ending value": ",.2f"}.get(key, ".2%")
        prefix = "$" if key == "Ending value" else ""
        left, right = (display(v, fmt) for v in (strategy[key], benchmark[key]))
        difference = strategy[key] - benchmark[key]
        if pd.isna(difference):
            note = "Difference unavailable"
        elif key == "Maximum drawdown":
            loss_gap = abs(strategy[key]) - abs(benchmark[key])
            direction = "shallower" if loss_gap < 0 else "deeper"
            note = (f"{abs(loss_gap) * 100:.2f} pp {direction}"
                    if abs(loss_gap) >= .00005 else "Same loss at display precision")
        elif key == "Ending value":
            note = f"{'+' if difference >= 0 else '−'}${abs(difference):,.2f} vs benchmark"
        elif key == "Sharpe ratio":
            note = f"{difference:+.3f} vs benchmark"
        else:
            note = f"{difference * 100:+.2f} pp vs benchmark"
            if key == "Annualized volatility":
                note += " volatility"
        cards.append(f'<article class="bi-card"><h3>{label}</h3><strong>{prefix}{left}</strong>'
                     f'<small>Fixed 40/60 · {prefix}{right}</small><small class="bi-diff">{note}</small></article>')
    st.html('<div class="bi-grid">' + "".join(cards) + "</div>")


def open_simulator():
    st.session_state["section"] = PAGES[2]


def overview(wealth, perf):
    st.write("BalanceInvest adjusts exposure to U.S. stocks as expected volatility changes. "
             "It is designed for risk-averse U.S. investors with a long horizon, including those "
             "approaching retirement who want to balance growth with smaller losses.")
    st.button("Explore your portfolio", type="primary", on_click=open_simulator)
    comparison_cards(perf, METRIC_LABELS)
    with st.container(border=True):
        investor_insight(perf)
    st.subheader("Growth of $1")
    show_spy = st.toggle("Include SPY for context", key="include_spy")
    comparison_chart(wealth[PAIR + ([model.EQUITY] if show_spy else [])], "overview_growth", "Value of $1")


def investor_insight(perf):
    strategy, benchmark = (perf.loc[name] for name in PAIR)
    growth = 100 * (strategy["CAGR"] - benchmark["CAGR"])
    risk = 100 * (strategy["Annualized volatility"] - benchmark["Annualized volatility"])
    drawdown = 100 * (abs(strategy["Maximum drawdown"]) - abs(benchmark["Maximum drawdown"]))
    st.subheader("What this means for you")
    if pd.isna(risk):
        st.write("Select at least two months to compare how much monthly returns varied.")
        return
    direction = lambda delta: "higher" if delta > 0 else "lower"
    summary = []
    for delta, label in [(growth, "compound growth"), (risk, "volatility"), (drawdown, "peak-to-trough loss")]:
        summary.append(f"{abs(delta):.2f} percentage points {direction(delta)} {label}"
                       if abs(delta) >= 0.005 else f"essentially the same {label}")
    st.write(f"Over this period the strategy had **{summary[0]}**, **{summary[1]}**, "
             f"and **{summary[2]}** versus fixed 40/60. These differences describe the selected historical "
             "sample. Near retirement, the timing of losses can matter when taking withdrawals.")


def set_vix(value):
    st.session_state.hypothetical_vix = value


def explorer(reference, base, lower, upper):
    st.subheader("How does VIX change the allocation?")
    st.write("Choose a hypothetical VIX level to see the target for the following month. "
             "The historical backtest uses observed VIX signals independently of this slider.")
    st.caption("VIX summarizes the size of stock market swings implied by S&P 500 options. "
               "A higher reading signals greater expected swings in either direction.")
    st.session_state.setdefault("hypothetical_vix", round(reference, 2))
    with st.container(horizontal=True, gap="small"):
        for name, value in VIX_PRESETS.items():
            st.button(f"{name} · {value:.0f}", on_click=set_vix, args=(value,),
                      type="primary" if st.session_state.hypothetical_vix == value else "secondary")
    left, right = st.columns(2)
    vix = left.slider("Hypothetical VIX", 5.0, 90.0, step=0.01, key="hypothetical_vix")
    amount = right.number_input("Illustrative investment (USD)", min_value=1, max_value=100_000_000,
                                value=10_000, step=500, key="illustrative_amount")
    equity = float(model.equity_target(vix, reference, base, lower, upper))
    raw_target = base * reference / vix
    if lower == upper:
        message = "The chosen limits fix the stock weight."
    elif raw_target <= lower:
        message = "The minimum equity limit is active."
    elif raw_target >= upper:
        message = "The maximum equity limit is active."
    else:
        message = "The stock allocation is within the chosen limits."
    left, right = st.columns([1, 2])
    with left:
        st.plotly_chart(go.Figure(go.Pie(
            labels=["SPY · Stocks", "IEI · Treasuries"], values=[equity, 1 - equity],
            hole=.65, sort=False, marker_colors=[NAVY, TEAL], textinfo="percent",
        )).update_layout(height=275, margin=dict(l=12, r=12, t=12, b=12),
                        legend=dict(orientation="h", y=-.06), font_color=NAVY),
            width="stretch", key="hypothetical_mix", config={"displayModeBar": False})
        st.write(f"At a VIX of **{vix:.2f}**, the rule targets **{equity:.1%} SPY** and "
                 f"**{1-equity:.1%} IEI**. {message}")
        st.caption("As VIX rises, dividing by a larger number reduces the stock target until the floor applies.")
    with right:
        grid = np.linspace(5, 90, 350)
        fig = go.Figure()
        fig.add_scatter(x=grid, y=model.equity_target(grid, reference, base, lower, upper),
                        name="Equity target", mode="lines", line_color=NAVY, hovertemplate="%{y:.1%}")
        fig.add_scatter(x=[vix], y=[equity], name="Your hypothetical VIX", mode="markers",
                        marker=dict(size=11, color=TEAL), hovertemplate="%{y:.1%}")
        fig.add_hline(y=lower, line_dash="dot", line_color=GRAY)
        fig.add_hline(y=upper, line_dash="dot", line_color=GRAY)
        fig.update_yaxes(range=[-.03, 1.03])
        chart(fig, "vix_curve", "Target SPY weight", ".0%", "Hypothetical VIX", height=310)
        st.caption(f"Reference VIX {reference:.2f} · Dotted lines show the equity limits")


    st.subheader("Illustrative allocation versus fixed 40/60")
    fig = go.Figure()
    for name, color, values in [
        ("SPY · Stocks", NAVY, [equity, model.BASE]),
        ("IEI · Treasuries", TEAL, [1 - equity, 1 - model.BASE]),
    ]:
        fig.add_bar(x=PAIR, y=values, name=name, marker_color=color,
                    customdata=[weight * amount for weight in values],
                    hovertemplate="%{y:.1%} · %{customdata:$,.2f}",
                    text=[f"${weight * amount:,.0f}" if weight >= .08 else "" for weight in values],
                    textposition="inside", textfont_color="#FFFFFF")
    fig.update_layout(barmode="stack")
    fig.update_yaxes(range=[0, 1])
    chart(fig, "allocation_comparison", "Portfolio weight", ".0%", height=270)
    st.caption(f"Strategy · SPY ${equity * amount:,.2f} · IEI ${(1-equity) * amount:,.2f}   |   "
               f"Fixed 40/60 · SPY ${model.BASE * amount:,.2f} · IEI ${(1-model.BASE) * amount:,.2f}")


def simulator_results(returns, weights, turnover, wealth, perf):
    dollars = wealth[PAIR] * st.session_state.initial
    st.subheader("Backtest comparison")
    comparison_cards(perf.assign(**{"Ending value": dollars.iloc[-1]}),
                     {"Ending value": "Ending portfolio value", **METRIC_LABELS})
    with st.container(border=True):
        investor_insight(perf)
    view = st.segmented_control("Portfolio value display", ["Dollars", "Growth of $1"], default="Dollars", key="value_view")
    if view == "Growth of $1":
        comparison_chart(wealth[PAIR], "sim_normalized", "Value of $1")
    else:
        comparison_chart(dollars, "sim_dollars", "Portfolio value (USD)", "$,.0f")
    with st.expander("Trading activity and download"):
        fees = model.trading_fees(returns[PAIR], turnover, dollars.shift(1).loc[returns.index],
                                  st.session_state.cost)
        st.write(f"Total estimated trading costs: **${fees[model.STRATEGY].sum():,.2f}** for the strategy "
                 f"and **${fees[model.BENCHMARK].sum():,.2f}** for fixed 40/60.")
        export = pd.concat([returns[PAIR].add_suffix(" net monthly return"),
                            weights.rename("Strategy SPY weight held"), turnover.add_suffix(" two-sided turnover"),
                            fees.add_suffix(" trading cost USD"), dollars.add_suffix(" value USD")], axis=1)
        st.download_button("Download backtest CSV", export.to_csv(index_label="Month"),
                           file_name="balanceinvest-backtest.csv", mime="text/csv")


def risk_charts(returns, wealth, weights, rf):
    choices = ["Growth", "Drawdowns", "Equity weight", "Rolling volatility", "Rolling Sharpe", "Annual returns"]
    view = st.segmented_control("Chart", choices, default="Drawdowns", key="risk_chart") or "Drawdowns"
    explanations = {
        "Growth": "Shows how a starting dollar compounded over the selected period.",
        "Drawdowns": "Shows how far each portfolio fell below its own previous peak. Deeper losses need larger recoveries.",
        "Equity weight": "Shows how much of each portfolio was exposed to stocks during each month.",
        "Rolling volatility": "Shows how much returns fluctuated in consecutive 36-month windows.",
        "Rolling Sharpe": "Compares excess return per unit of excess-return volatility over each 36-month window.",
        "Annual returns": "Shows gains and losses grouped by calendar year.",
    }
    st.caption(explanations[view])
    if view == "Growth":
        comparison_chart(wealth[PAIR], "risk_growth", "Value of $1")
    elif view == "Drawdowns":
        values = wealth[PAIR]
        comparison_chart(values / values.cummax() - 1, "drawdown", "Decline from peak", ".1%")
    elif view == "Equity weight":
        comparison_chart(pd.DataFrame({model.STRATEGY: weights, model.BENCHMARK: model.BASE}),
                         "allocation", "SPY weight held", ".1%")
    elif view in ("Rolling volatility", "Rolling Sharpe"):
        if len(returns) < model.ROLLING_MONTHS:
            st.info(f"Select at least {model.ROLLING_MONTHS} months for a rolling estimate.")
        else:
            volatility, sharpe = model.rolling_metrics(returns[PAIR], rf)
            comparison_chart(volatility if view == "Rolling volatility" else sharpe,
                             "rolling", f"{model.ROLLING_MONTHS}-month {view.lower()}", ".2%" if
                             view == "Rolling volatility" else ".2f")
    else:
        annual = (1 + returns[PAIR]).groupby(returns.index.year).prod() - 1
        comparison_chart(annual.set_axis(annual.index.astype(str)), "annual", "Return", ".1%", bars=True)
        st.caption("The first and last years may represent partial calendar years.")


def stress_periods(returns):
    st.subheader("How the portfolios held up in market stress")
    st.caption("Compounded returns after trading costs. Each card uses the full stated window.")
    cards = []
    for name, (start, end) in STRESS_PERIODS.items():
        segment = returns.loc[start:end, PAIR]
        expected = pd.date_range(start, end, freq="MS")
        period = f"{expected[0]:%b %Y}–{expected[-1]:%b %Y}"
        if segment.index.equals(expected):
            strategy, benchmark = (1 + segment).prod() - 1
            detail = f"<strong>{strategy:.2%}</strong><small>Fixed 40/60 · {benchmark:.2%}</small>"
        else:
            detail = "<small>Full window outside the selected period</small>"
        cards.append(f'<article class="bi-card"><h3>{name}</h3><small>{period}</small>{detail}</article>')
    st.html('<div class="bi-grid">' + "".join(cards) + "</div>")



def simulation(returns):
    st.subheader("Hypothetical 10-year outcomes")
    st.write("This illustration resamples paired 12-month blocks from the selected historical period "
             "to build 10,000 hypothetical 10-year paths. Historical patterns can change.")
    if len(returns) < model.BOOTSTRAP_BLOCK:
        st.info("Select at least 12 return months to use the bootstrap.")
        return
    terminal, loss = scenarios(returns[PAIR])
    dollars = terminal * st.session_state.initial
    quantiles = dollars.quantile([.05, .50, .95])
    cards = []
    for name in PAIR:
        low, median, high = quantiles[name]
        cards.append(f'<article class="bi-card"><h3>{name}</h3><strong>${median:,.0f}</strong>'
                     f'<small>Median ending value · 5th–95th percentile: ${low:,.0f}–${high:,.0f}</small>'
                     f'<small class="bi-diff">{loss[name]:.1%} of paths fell more than 15% from a peak</small></article>')
    st.html('<div class="bi-grid">' + "".join(cards) + "</div>")
    st.caption("The percentile range describes the middle 90% of simulated ending values. "
               "A path can finish above its starting value after a substantial drawdown along the way.")
    fig = go.Figure()
    for name in PAIR:
        fig.add_histogram(x=dollars[name], name=name, marker_color=COLORS[name],
                          opacity=.55, histnorm="percent", nbinsx=45,
                          hovertemplate="Ending value: %{x:$,.0f}<br>Share: %{y:.1f}%")
    fig.update_layout(barmode="overlay")
    chart(fig, "bootstrap", "% of simulated outcomes per bin", x_title="Hypothetical ending value (USD)")

def methodology(reference):
    st.subheader("The monthly investment process")
    st.html("""
<ol class="bi-grid bi-steps">
<li class="bi-card">Observe VIX before month-end.</li>
<li class="bi-card">Calculate the target equity weight.</li>
<li class="bi-card">Apply the equity limits.</li>
<li class="bi-card">Rebalance and deduct costs.</li>
<li class="bi-card">Hold the new weights for the following month.</li>
</ol>
""")
    st.subheader("Calculation assumptions")
    st.write(f"The equity target is base equity × {reference:.2f} ÷ observed VIX, clipped to the "
             "chosen limits. IEI receives the remaining weight. The reference averages 1990–2006 signals. "
             "Each signal uses the VIX close one trading day before month-end. Target weights are "
             "set at month-end and shifted one month before applying ETF returns.")
    st.write("The portfolios rebalance monthly. Two-sided turnover is twice the absolute difference between "
             "the drifted and target equity weights. The cost rate multiplies that turnover and pre-trade "
             "month-end wealth and is charged in that month. Fixed 40/60 uses the same costs and dates.")
    st.subheader("Data sources")
    st.markdown("""
- [Yahoo Finance](https://finance.yahoo.com/) supplies monthly USD closes for SPY and IEI adjusted for
  splits and distributions, plus daily VIX. Available returns span February 2007 to October 2026.
- [FRED TB3MS](https://fred.stlouisfed.org/series/TB3MS) supplies the U.S. 3-month Treasury bill rate.
  The notebook divides the annual percent quote by 1,200 to form a monthly risk-free return.
""")
    with st.expander("Financial metric definitions"):
        st.markdown("""
- **Average return** is the monthly mean times 12. **CAGR** is the constant yearly compound growth rate.
  **Volatility** is the monthly sample standard deviation times √12. **Sharpe** divides annualized mean
  excess return by annualized excess-return volatility. **Drawdown** is the decline from the running
  peak, including starting wealth. Rolling metrics use 36 months.
- **Beta** measures sensitivity to the fixed benchmark in the monthly excess-return regression.
  **Jensen’s alpha** is its intercept multiplied by 12. The **regression information ratio** divides
  annualized alpha by annualized residual volatility. The **tracking-error information ratio** divides
  annualized active return by annualized tracking error, the variability of active returns.
""")
    st.subheader("Risks and limitations")
    st.write("SPY and IEI concentrate exposure in U.S. large-cap stocks and intermediate Treasuries. "
             "Treasury prices can fall when rates rise. Inflation reduces purchasing power. Withdrawals, "
             "taxes and trading frictions beyond the entered cost are excluded. Month-end results can hide "
             "intramonth losses. A lagged signal and pre-sample reference address signal look-ahead, while "
             "asset selection may still reflect hindsight or survivorship bias.")
    st.write("Historical results reflect the observed sample and providers may revise the data. Hypothetical "
             "bootstrap paths reuse past return blocks and cannot represent every future market condition.")
    st.markdown("[GitHub source](https://github.com/HannaSchlesiger/balanced-portfolio-simulator) · "
                "[README and setup](https://github.com/HannaSchlesiger/balanced-portfolio-simulator#readme) · "
                "[AI disclosure](https://github.com/HannaSchlesiger/balanced-portfolio-simulator/blob/main/AI_DISCLOSURE.md)")
    st.info("Educational group assignment. This dashboard does not provide personalized investment advice.")


def main():
    st.set_page_config(page_title="BalanceInvest | Portfolio Research", layout="wide")
    st.html(STYLES + """
<div class="bi-brand">
  <span class="bi-mark" aria-hidden="true"><i></i><i></i><i></i></span>
  <div><h1>BalanceInvest</h1><p>Adaptive allocation. Disciplined risk management.</p></div>
</div>
""")
    try:
        with st.spinner("Loading historical observations…"):
            inputs = market_data()
    except Exception:
        st.error("Historical data from Yahoo Finance or FRED could not be loaded or validated. Please retry shortly.")
        return
    views = st.tabs(PAGES, key="section", on_change="rerun")
    overview_tab, explorer_tab, simulator_tab, risk_tab, methodology_tab = views
    months = list(inputs.returns.index)
    with simulator_tab:
        controls(months)
    with methodology_tab:
        methodology(inputs.reference_vix)
    s = st.session_state
    base, lower, upper = s.base / 100, s.floor / 100, s.cap / 100
    if not 0 <= lower <= base <= upper <= 1 or s.start is None or s.end is None or s.start > s.end:
        # Keep widget values while validation temporarily hides the result views.
        for key in ("hypothetical_vix", "illustrative_amount", "include_spy", "value_view", "risk_chart"):
            if key in s:
                s[key] = s[key]
        for tab in (overview_tab, explorer_tab, simulator_tab, risk_tab):
            tab.error("Choose an ordered date range and equity weights with minimum ≤ base ≤ maximum.")
        return
    returns, weights, turnover = backtest(inputs, s.cost, lower, upper, base, s.start, s.end)
    wealth = model.wealth_path(returns)
    rf = inputs.risk_free.reindex(returns.index)
    perf = pd.DataFrame({name: model.performance(returns[name], rf) for name in PAIR}).T
    relative = pd.DataFrame({
        name: model.relative_metrics(returns[name], returns[model.BENCHMARK], rf) for name in PAIR
    }).T
    with overview_tab:
        active_caption(s.start, s.end, months)
        overview(wealth, perf)
    with explorer_tab:
        active_caption(s.start, s.end, months)
        explorer(inputs.reference_vix, base, lower, upper)
    with simulator_tab:
        active_caption(s.start, s.end, months)
        simulator_results(returns, weights, turnover, wealth, perf)
    with risk_tab:
        active_caption(s.start, s.end, months)
        risk_charts(returns, wealth, weights, rf)
        with st.expander("Benchmark comparison and metric definitions"):
            metric_table(pd.concat([perf, relative], axis=1))
            st.caption("See Methodology & Transparency for metric definitions. A dash indicates an undefined ratio.")
        stress_periods(returns)
        if risk_tab.open:
            simulation(returns)


if __name__ == "__main__":
    main()
