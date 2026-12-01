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
BAND = {S: "rgba(23,23,23,0.08)", B: "rgba(163,163,163,0.18)"}


def distribution(series, bins, x_hover):
    """Distributions on common bins as thin lines: strategy solid with light fill, benchmark grey dashed."""
    fig = go.Figure()
    centers = (bins[:-1] + bins[1:]) / 2
    for n in (B, S):
        counts, _ = np.histogram(series[n], bins=bins)
        share = 100 * counts / len(series[n])
        fig.add_scatter(x=centers, y=share, name=n, mode="lines", line_shape="spline",
                        line=dict(color=CH.color(n), width=CH.WIDTH[n], dash=CH.dash(n), smoothing=0.6),
                        fill="tozeroy" if n == S else None, fillcolor="rgba(23,23,23,0.06)",
                        hovertemplate=x_hover + ": %{y:.1f}% of paths<extra>" + n + "</extra>")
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
        CH.show(fig, "mc_fan")

    a, b = st.columns(2)
    with a, ui.card("term"):
        ui.card_header("End-value distribution", "Share of simulated paths per value range; the most extreme 0.5% are outside the axis")
        lo = min(terminal[S].min(), terminal[B].min()) * initial
        hi = np.percentile(np.concatenate([terminal[S], terminal[B]]) * initial, 99.5)
        fig = distribution({n: terminal[n] * initial for n in PAIR}, np.linspace(lo, hi, 36), "$%{x:,.0f}")
        fig.add_vline(x=initial, line=dict(color=CH.LINE2, width=1))
        CH.layout(fig, None, ".0f", height=250)
        fig.update_xaxes(tickformat="$,.0f")
        fig.update_yaxes(ticksuffix="%")
        CH.show(fig, "mc_terminal")
    with b, ui.card("mdd"):
        ui.card_header("Worst-drawdown distribution", "Deepest fall from a peak within each path; the deepest 0.5% are outside the axis")
        lo = np.percentile(np.concatenate([dd[S], dd[B]]), 0.5)
        fig = distribution(dd, np.arange(np.floor(lo * 50) / 50, 0.0001, 0.02), "%{x:.0%}")
        fig.add_vline(x=-0.15, line=dict(color=CH.NEG, dash="dot", width=1), annotation_text="−15%",
                      annotation_position="top left", annotation_font=dict(size=11, color=CH.NEG))
        CH.layout(fig, None, ".0f", height=250)
        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(ticksuffix="%")
        CH.show(fig, "mc_dd")

    a, b = st.columns([1.2, 1])
    with a, ui.card("mc-table"):
        ui.card_header("Simulation summary", f"For {ui.usd(initial)} invested; growth multiple per $1 in grey")
        rows = {}
        for k in summary.index:
            f = (lambda v: ui.pct(v, 1)) if k.startswith(("Probability", "Median worst")) else \
                (lambda v: f"{ui.usd(v * initial)} <span class='m' style='font-size:11.5px'>{v:.2f}×</span>")
            label = k.replace(" of $1", "").replace(" (bad case)", "").replace(" (good case)", "")
            rows[label] = {S: f(sv[k]), B: f(bv[k])}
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

    U.academic_note(
        f"`np.random.RandomState({C.SEED})`, then for each of {C.N_SIM:,} paths "
        f"`randint(0, T − {C.BLOCK} + 1, {n_months // C.BLOCK})` (legacy generator, one call per path); paths are "
        "$\\prod(1+R)$ of the drawn months; worst drawdown per path uses the starting $1 as the first peak. "
        f"Sample: {pd.Timestamp(s.start):%b %Y}–{pd.Timestamp(s.end):%b %Y}. The base-case setting is the official "
        "sample with a 10-year horizon.")
