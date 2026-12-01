"""Outlook: paired 12-month block bootstrap of the realised strategy and benchmark returns."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from views import common as U
from views import ui

S, B = C.STRATEGY, C.BENCHMARK
PAIR = [S, B]
BAND = {S: "rgba(43,99,166,0.14)", B: "rgba(181,130,49,0.16)"}


def fan_chart(fans, n_months, initial):
    x = np.arange(n_months + 1) / 12
    fig = go.Figure()
    for n in (B, S):
        f = fans[n] * initial
        fig.add_scatter(x=x, y=f[95], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=x, y=f[5], mode="lines", line=dict(width=0), fill="tonexty", fillcolor=BAND[n],
                        name=f"{n} 5th–95th", hoverinfo="skip")
        fig.add_scatter(x=x, y=f[50], mode="lines", name=f"{n} median",
                        line=dict(color=CH.color(n), width=2.1, dash=CH.dash(n)),
                        hovertemplate="$%{y:,.0f}<extra>" + n + " median</extra>")
    fig.add_hline(y=initial, line=dict(color=CH.LINE2, width=1))
    CH.layout(fig, None, "$,.0f", x_title="Years", height=360)
    return fig


def distribution_chart(values, x_format):
    """Compare the share of paths in common, equal-width bins."""
    edges = np.histogram_bin_edges(np.concatenate([values[n] for n in PAIR]), bins=40)
    centers = (edges[:-1] + edges[1:]) / 2
    fig = go.Figure()
    for n in (B, S):
        counts, _ = np.histogram(values[n], bins=edges)
        fig.add_bar(
            x=centers, y=counts / len(values[n]), width=np.diff(edges), name=n,
            marker_color=CH.color(n), opacity=0.65,
            customdata=np.column_stack((edges[:-1], edges[1:])),
            hovertemplate=("%{customdata[0]:" + x_format + "} to %{customdata[1]:" + x_format
                           + "}<br>%{y:.1%} of paths<extra>" + n + "</extra>"),
        )
    CH.layout(fig, "Share of paths", ".0%", height=270, hover="closest")
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(tickformat=x_format)
    return fig


def render():
    s = U.checked_scenario()
    head_l, head_r = st.columns([2.6, 1.4], vertical_alignment="bottom")
    with head_l:
        ui.page_title("Outlook", "Historical bootstrap scenarios: an illustrative range of outcomes, conditional on the observed sample.",
                      ui.scenario_chip(s.is_official(), s.describe()))
    with head_r:
        c1, c2 = st.columns(2)
        c1.number_input("Initial investment (USD)", min_value=1_000, max_value=100_000_000, step=10_000, key="initial")
        c2.slider("Horizon (years)", 1, 30, key="mc_years",
                  help="A whole number of 12-month blocks; 10 years is the base-case setting.")
    years, initial = st.session_state.mc_years, st.session_state.initial
    n_months = 12 * years
    summary, ahead, fans, terminal, dd, n_paths, _ = U.monte_carlo(**s.as_dict(), n_months=n_months)
    dd_label = [k for k in summary.index if k.startswith("Probability of a drawdown")][0]
    sv, bv = summary[S], summary[B]

    ui.kpi_row([
        dict(label=f"Median value after {years} years", value=ui.usd(sv["Median value of $1"] * initial),
             sub=f"Benchmark {ui.usd(bv['Median value of $1'] * initial)}"),
        dict(label="5th percentile (bad case)", value=ui.usd(sv["5th percentile (bad case)"] * initial),
             sub=f"Benchmark {ui.usd(bv['5th percentile (bad case)'] * initial)}"),
        dict(label="Probability of a loss", value=ui.pct(sv["Probability of a loss"], 1),
             sub=f"Benchmark {ui.pct(bv['Probability of a loss'], 1)}", tip="Share of paths ending below the initial investment."),
        dict(label="P(drawdown worse than −15%)", value=ui.pct(sv[dd_label], 1),
             delta=ui.pp(sv[dd_label] - bv[dd_label], 1), good=sv[dd_label] <= bv[dd_label],
             sub=f"Benchmark {ui.pct(bv[dd_label], 1)}"),
        dict(label="Strategy finishes ahead", value=ui.pct(ahead, 1), sub="of paired paths vs benchmark"),
    ])

    with ui.card("fan"):
        ui.card_header("Simulated portfolio value", f"Median and 5th–95th percentile band · {C.N_SIM:,} paired paths · "
                                                    f"blocks of {C.BLOCK} months · seed {C.SEED}")
        CH.show(fan_chart(fans, n_months, initial), "mc_fan")

    a, b = st.columns(2)
    with a, ui.card("term"):
        ui.card_header("End-value distribution", f"Portfolio value at the end of each path from {ui.usd(initial)}")
        values = {name: paths * initial for name, paths in terminal.items()}
        CH.show(distribution_chart(values, "$,.0f"), "mc_terminal")
    with b, ui.card("mdd"):
        ui.card_header("Worst-drawdown distribution", "Deepest fall from a peak within each path")
        fig = distribution_chart(dd, ".0%")
        fig.add_vline(x=-0.15, line_color=CH.NEG, line_dash="dot",
                      annotation_text="−15%", annotation_font_color=CH.NEG)
        CH.show(fig, "mc_dd")

    a, b = st.columns(2)
    with a, ui.card("mc-table"):
        ui.card_header("Simulation summary", f"Per $1 and for {ui.usd(initial)} invested")
        rows = {}
        for k in summary.index:
            f = (lambda v: ui.pct(v, 1)) if k.startswith(("Probability", "Median worst")) else \
                (lambda v: f"{v:.2f} <span class='m'>· {ui.usd(v * initial)}</span>")
            rows[k] = {S: f(sv[k]), B: f(bv[k])}
        ui.table(pd.DataFrame(rows).T, first_label="")
        out = summary.copy()
        out.loc["Strategy ends ahead of benchmark", S] = ahead
        st.download_button("Download summary (CSV)", out.to_csv(index_label="Measure"), "balanceinvest_outlook.csv",
                           "text/csv", icon=":material/download:")
    with b, ui.card("mc-read"):
        ui.card_header("How to read this")
        ui.insights([(c, h, b_) for (c, h), b_ in zip(
            [("Relative outcome", "Strategy vs benchmark on the same paths"),
             ("Drawdown risk", "Depth of losses along the way"), ("Range", "Bad case vs typical case")], I.mc_sentences(summary, ahead, dd_label))])

    ui.disclaimer(
        "These are historical bootstrap scenarios, not forecasts or guarantees. Each path strings together randomly drawn "
        f"blocks of {C.BLOCK} consecutive months of the realised net returns, using the same months for strategy and "
        "benchmark. Blocks keep calm and stormy months together within a year but break dependence at block boundaries. "
        "The method only reuses the observed history: it cannot produce crises worse than those in the data, a decade of "
        "high inflation or structural change. Values are nominal, before inflation and taxes.")
