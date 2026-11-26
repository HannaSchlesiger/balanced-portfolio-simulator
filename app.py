"""BalanceInvest Streamlit dashboard."""
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config as cfg
import metrics as m
from data_loader import MarketDataError, load_prices
from portfolio import FREQUENCIES, backtest, daily_returns

NAVY, BLUE, GREEN, GOLD = "#132845", "#235CC8", "#168064", "#A76512"
SELECTED, BALANCED = "Selected allocation", "60/40 portfolio"
EQUITIES, BONDS = "100% equities", "100% bonds"
COLORS = {SELECTED: NAVY, EQUITIES: BLUE, BONDS: GREEN, BALANCED: GOLD}
DEFAULTS = {
    "equity": cfg.DEFAULT_EQUITY_PERCENT,
    "investment": cfg.DEFAULT_INVESTMENT,
    "start": cfg.DEFAULT_START,
    "end": cfg.DEFAULT_END,
    "frequency": cfg.DEFAULT_REBALANCING,
    "cost": cfg.DEFAULT_COST_BPS,
}


@st.cache_data(ttl=3600, show_spinner=False, max_entries=32)
def market_prices(tickers, start, end):
    return load_prices(tickers, start, end)


def reset():
    st.session_state.update(DEFAULTS)


def settings():
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)
    with st.sidebar:
        st.header("Portfolio settings")
        equity = st.slider("Equity allocation", 0, 100, step=5, format="%d%%", key="equity")
        st.caption(f"Bond allocation · {100 - equity}%")
        investment = st.number_input(f"Initial investment ({cfg.CURRENCY})", min_value=1.0,
                                     step=100.0, format="%.2f", key="investment")
        st.subheader("Backtesting period")
        start = st.date_input("Start date", min_value=date(1900, 1, 1),
                              max_value=date.today(), key="start")
        end = st.date_input("End date", min_value=date(1900, 1, 1),
                            max_value=date.today(), key="end")
        frequency = st.selectbox("Rebalancing frequency", list(FREQUENCIES), key="frequency")
        cost = st.number_input("Transaction costs (bps)", min_value=0.0,
                               max_value=float(cfg.MAX_COST_BPS) - 0.01,
                               step=1.0, format="%.2f", key="cost",
                               help="One basis point is 0.01% of the dollars bought or sold.")
        st.button("Reset settings", on_click=reset, width="stretch")
    return equity, investment, start, end, frequency, cost


def percent(value):
    return f"{value:.2%}" if pd.notna(value) else "Unavailable"


def number(value):
    return f"{value:.2f}" if pd.notna(value) else "Unavailable"


def money(value):
    return f"{cfg.CURRENCY} {value:,.2f}"


def show(fig, key, x=None, y=None, height=360, hover="x unified"):
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=12, r=16, t=22, b=14),
        font=dict(color=NAVY), legend=dict(orientation="h", y=1.02, yanchor="bottom"),
        xaxis_title=x, yaxis_title=y, hovermode=hover,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False})


def line_chart(series, key, y, percent_axis=False):
    fig = go.Figure()
    for name, values in series.items():
        fig.add_scatter(x=values.index, y=values, name=name, mode="lines",
                        line=dict(color=COLORS.get(name, NAVY), width=3 if name == SELECTED else 2),
                        hovertemplate="%{y:" + (".2%" if percent_axis else ".3f") + "}")
    if percent_axis:
        fig.update_yaxes(tickformat=".0%")
    show(fig, key, "Date", y)


def overview(equity):
    chart, description = st.columns(2)
    with chart:
        st.subheader("Target allocation")
        fig = go.Figure(go.Pie(labels=["Equities", "Bonds"], values=[equity, 100 - equity],
                               hole=0.72, sort=False, marker_colors=[BLUE, GREEN],
                               textinfo="percent", hovertemplate="%{label} · %{percent}<extra></extra>"))
        fig.add_annotation(text=f"<b>{equity} / {100 - equity}</b>", showarrow=False,
                           font=dict(size=29, color=NAVY))
        show(fig, "allocation", height=300, hover="closest")
    with description:
        st.subheader("Investment objective")
        st.write("The original 60/40 mix seeks long-term capital appreciation with less volatility "
                 "and downside exposure than an all-equity portfolio. It is designed for moderately "
                 "risk-averse retail investors with a long investment horizon.")
        st.markdown(f"**Equities · {equity}%** — {cfg.EQUITY_NAME} ({cfg.EQUITY_TICKER}, provisional) "
                    "provides exposure to global stock markets and their price swings.")
        st.markdown(f"**Bonds · {100 - equity}%** — {cfg.BOND_NAME} ({cfg.BOND_TICKER}, provisional) "
                    "provides investment-grade U.S. bond exposure and is sensitive to interest rates and credit spreads.")
        if equity == 100:
            st.write("The selected portfolio is fully exposed to equity-market risk.")
        elif equity == 0:
            st.write("The selected portfolio is fully exposed to bond-market risk.")
        else:
            st.write("The selected mix carries both equity and bond risk. Both holdings can lose value together.")
    st.caption("Diversification does not guarantee positive returns or capital protection.")


def performance(results, returns, equity):
    selected = results[SELECTED].values
    cards = {
        "Initial investment": money(selected.iloc[0]),
        "Final portfolio value": money(selected.iloc[-1]),
        "Cumulative return": percent(m.cumulative_returns(returns[SELECTED]).iloc[-1]),
        "Annualized average return": percent(m.annualized_average_return(returns[SELECTED])),
        "CAGR": percent(m.cagr(selected)),
    }
    for column, (label, value) in zip(st.columns(len(cards)), cards.items()):
        column.metric(label, value)
    names = [SELECTED, EQUITIES, BONDS] + ([BALANCED] if equity != 60 else [])
    st.subheader("Growth of one unit invested")
    line_chart({name: results[name].values / results[name].values.iloc[0] for name in names},
               "growth", "Normalized portfolio value")
    st.subheader("Calendar-year returns")
    fig = go.Figure()
    for name in names:
        years = m.annual_returns(returns[name])
        fig.add_bar(x=years.index.astype(str), y=years, name=name, marker_color=COLORS[name],
                    hovertemplate="%{y:.2%}")
    fig.update_layout(barmode="group")
    fig.update_xaxes(type="category")
    fig.update_yaxes(tickformat=".0%")
    show(fig, "annual_returns", "Calendar year", "Return")
    st.caption("The first and last years reflect only the portion of the year included in the sample.")


def scatter(summary, key):
    fig = go.Figure()
    for name, row in summary.iterrows():
        fig.add_scatter(
            x=[row["Annualized volatility"]], y=[row["Annualized average return"]],
            name=name, mode="markers",
            marker=dict(size=14 if name in (BALANCED, SELECTED) else 10,
                        color=COLORS.get(name, "#647996"),
                        symbol="circle-open" if name == SELECTED else
                               "diamond" if name == BALANCED else "circle"),
            hovertemplate="%{fullData.name}<br>Volatility %{x:.2%}<br>Return %{y:.2%}<extra></extra>",
        )
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    show(fig, key, "Annualized volatility", "Annualized arithmetic return", hover="closest")


def risk(results, returns, summary, prices):
    selected, benchmark = returns[SELECTED], returns[EQUITIES]
    values = results[SELECTED].values
    cards = [
        ("Annualized volatility", percent(m.annualized_volatility(selected)), "Typical spread of returns, expressed on an annual scale."),
        ("Sharpe ratio", number(m.sharpe_ratio(selected)), "Return above the assumed risk-free rate per unit of total volatility."),
        ("Maximum drawdown", percent(m.maximum_drawdown(values)), "Largest percentage decline from an earlier peak to a later trough."),
        ("Beta", number(m.beta(selected, benchmark)), "Sensitivity to movements in the provisional equity benchmark."),
        ("Jensen’s alpha", percent(m.jensens_alpha(selected, benchmark)), "Annualized excess return after accounting for equity benchmark exposure."),
        ("Information ratio", number(m.information_ratio(selected, benchmark)), "Average return relative to the equity benchmark per unit of variability in that difference."),
    ]
    for offset in (0, 3):
        for card, (label, value, help_text) in zip(st.columns(3), cards[offset:offset + 3]):
            card.metric(label, value, help=help_text)
    st.subheader("Historical drawdown")
    line_chart({name: m.drawdown(results[name].values) for name in (SELECTED, EQUITIES, BONDS)},
               "drawdowns", "Decline from peak", True)
    st.subheader(f"Rolling volatility · {cfg.ROLLING_WINDOW} trading days")
    rolling = m.rolling_volatility(selected)
    if rolling.notna().any():
        line_chart({name: m.rolling_volatility(returns[name]) for name in (SELECTED, EQUITIES, BONDS)},
                   "rolling", "Annualized volatility", True)
    else:
        st.info(f"Select at least {cfg.ROLLING_WINDOW + 1} shared closes for rolling volatility.")
    st.subheader("Historical risk and return")
    scatter(summary, "risk_scatter")
    st.subheader("Equity–bond correlation")
    correlation = daily_returns(prices).corr()
    fig = px.imshow(correlation, text_auto=".2f", zmin=-1, zmax=1,
                    color_continuous_scale=["#168064", "#F5F7FC", "#235CC8"], aspect="auto",
                    labels={"color": "Pearson r"})
    show(fig, "correlation", height=285, hover="closest")
    st.caption("Correlation ranges from −1 (opposite movements) to +1 (same direction). It can change over time.")


def comparison(summary):
    st.subheader("Compare allocations")
    formats = {column: percent for column in summary if column not in ("Sharpe ratio", "Final portfolio value")}
    formats.update({"Sharpe ratio": number, "Final portfolio value": money})
    def highlight(row):
        return ["background-color: #FEF1D8; color: #132845;" if row.name == BALANCED else ""] * len(row)
    st.dataframe(summary.style.format(formats).apply(highlight, axis=1), width="stretch")
    st.caption("The highlighted row marks the original 60/40 mix. Each strategy uses the same dates, "
               "currency, starting capital, transaction fee rate and rebalancing convention.")
    st.subheader("Return versus volatility")
    scatter(summary, "comparison_scatter")


def methodology(start, end):
    st.subheader("Data and assumptions")
    st.markdown(f"""
- **Source and assets.** {cfg.DATA_SOURCE}. Provisional equity ETF: {cfg.EQUITY_NAME} ({cfg.EQUITY_TICKER}).
  Provisional bond ETF: {cfg.BOND_NAME} ({cfg.BOND_TICKER}). Values are in {cfg.CURRENCY} with no currency conversion.
- **Sample.** Requested dates are inclusive: {start:%d %b %Y} to {end:%d %b %Y}. The effective sample
  is reported above the tabs when data is available. Tests use daily adjusted closing prices, which
  account for splits and distributions. Coverage is trimmed to common dates and reported gaps inside
  the common period stop the calculation. Dates omitted by both feeds cannot be identified from the feed alone.
- **Benchmarks.** The equity-only and bond-only portfolios use the same effective dates and starting wealth.
  The equity-only benchmark supplies the daily market returns for beta, alpha and information ratio.
- **Risk-free rate.** The provisional constant annual effective rate is **{cfg.RISK_FREE_RATE:.2%}**.
  Its daily equivalent is (1 + annual rate)^(1/{cfg.TRADING_DAYS}) − 1.
- **Execution.** The initial allocation is funded at the first shared close. Holdings drift until the first
  shared close of a new month, quarter or year, depending on the setting. The existing holdings earn
  that day's return. Trades at that close set the target weights for the next price interval. Buy and Hold makes
  no subsequent trades. Calendar boundaries are known in advance. The model assumes execution at adjusted-close
  equivalents and fractional holdings. There is no initial funding fee or final liquidation.
- **Trading costs.** The fee rate equals basis points divided by 10,000. The fee is that rate times the
  sum of absolute dollar purchases and sales. Target holdings are computed from wealth after fees.
""")
    st.subheader("How the metrics are calculated")
    st.markdown(f"""
- **Daily and cumulative returns.** Daily return is current closing wealth divided by preceding closing
  wealth minus one. Cumulative return multiplies the daily growth factors (1 + daily return), then
  subtracts one. Normalized wealth is current wealth divided by initial wealth. Calendar-year returns
  compound factors grouped by closing-date year.
- **Annualized average return and CAGR.** Multiply the mean daily return by {cfg.TRADING_DAYS}.
  CAGR raises final wealth divided by starting wealth to the power 365.25 / elapsed calendar days, then subtracts one.
- **Volatility and Sharpe.** Multiply the sample standard deviation of daily returns by √{cfg.TRADING_DAYS}.
  Rolling volatility applies the same formula within {cfg.ROLLING_WINDOW}-return windows.
  Sharpe divides annualized mean excess return by annualized volatility.
- **Drawdown.** Divide current wealth by its running peak and subtract one. Maximum drawdown is
  the lowest value in that series.
- **Beta and Jensen’s alpha.** Beta is daily covariance with the equity benchmark divided by benchmark
  variance. Alpha equals {cfg.TRADING_DAYS} times the mean daily portfolio excess return minus beta
  times the mean daily benchmark excess return, with both means inside the annualization.
- **Tracking error and information ratio.** Active return is portfolio return minus benchmark return.
  Tracking error annualizes the sample standard deviation of daily active returns. Information ratio
  divides annualized mean active return by tracking error. Degenerate ratios appear as unavailable.
- **Correlation.** Pearson correlation is daily equity–bond covariance divided by the product of their
  sample standard deviations.
""")
    st.subheader("Limitations and risks")
    st.write("The charts are hypothetical historical results under the displayed assumptions. Present-day "
             "ETF selection can introduce survivorship and selection bias. The trade schedule avoids using future "
             "returns to pick execution dates, but choosing parameters after observing outcomes can introduce "
             "look-ahead bias. Adjusted histories may be revised by the provider. The model omits taxes, cash "
             "flows, spreads and slippage beyond the entered proportional cost.")
    st.write("Equities can fall sharply. Rising rates can reduce bond prices, and wider credit spreads can "
             "hurt bond returns. Inflation can erode purchasing power. Foreign holdings and investors spending "
             "in another currency are exposed to exchange-rate changes. Historical results cannot predict future returns.")
    st.info("For education only. This dashboard does not provide personalized financial advice.")


def main():
    st.set_page_config(page_title="BalanceInvest", layout="wide")
    equity, investment, start, end, frequency, cost = settings()
    st.title("BalanceInvest")
    st.markdown("#### Interactive Portfolio & Risk Analysis")
    st.caption(f"Provisional ETFs · {cfg.EQUITY_TICKER} / {cfg.BOND_TICKER} · {cfg.CURRENCY} · {cfg.DATA_SOURCE}")
    prices, error = None, None
    try:
        with st.spinner("Loading adjusted market prices…"):
            prices = market_prices(cfg.TICKERS, start, end)
    except MarketDataError as failure:
        error = str(failure)
    if prices is not None:
        st.caption(f"Shared sample · {prices.index[0]:%d %b %Y} – {prices.index[-1]:%d %b %Y}"
                   f" · {len(prices):,} daily closes")
        allocations = {EQUITIES: 100, "80/20 portfolio": 80, BALANCED: 60,
                       "40/60 portfolio": 40, "20/80 portfolio": 20, BONDS: 0, SELECTED: equity}
        results = {name: backtest(prices, (weight / 100, (100 - weight) / 100),
                                  investment, frequency, cost) for name, weight in allocations.items()}
        returns = {name: daily_returns(result.values) for name, result in results.items()}
        summary = pd.DataFrame.from_dict({
            name: {
                "Annualized average return": m.annualized_average_return(returns[name]),
                "CAGR": m.cagr(result.values),
                "Annualized volatility": m.annualized_volatility(returns[name]),
                "Sharpe ratio": m.sharpe_ratio(returns[name]),
                "Maximum drawdown": m.maximum_drawdown(result.values),
                "Final portfolio value": result.values.iloc[-1],
            } for name, result in results.items()
        }, orient="index")
    overview_tab, performance_tab, risk_tab, comparison_tab, methodology_tab = st.tabs(
        ["Portfolio Overview", "Historical Performance", "Risk Analysis",
         "Strategy Comparison", "Methodology & Limitations"])
    with overview_tab:
        overview(equity)
    with methodology_tab:
        methodology(start, end)
    if error:
        for tab in (performance_tab, risk_tab, comparison_tab):
            tab.error(error)
    else:
        with performance_tab:
            performance(results, returns, equity)
        with risk_tab:
            risk(results, returns, summary, prices)
        with comparison_tab:
            comparison(summary)


if __name__ == "__main__":
    main()
