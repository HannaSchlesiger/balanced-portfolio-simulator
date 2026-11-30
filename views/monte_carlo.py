"""Page 7 - Monte Carlo Outlook: paired 12-month block bootstrap (notebook Section 7)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import charts as CH
from src import config as C
from src import interpretations as I
from views import common as U

PAIR = [C.STRATEGY, C.BENCHMARK]
FILL = {C.STRATEGY: "rgba(15,124,122,0.16)", C.BENCHMARK: "rgba(184,134,43,0.16)"}


def render():
    s = U.checked_scenario()
    U.page_header("Monte Carlo Outlook",
                  "Historical bootstrap scenarios: an illustrative range of 10-year outcomes, conditional on 2007–2026.")
    U.scenario_banner(s)

    c = st.columns([1, 1, 2])
    c[0].slider("Horizon (years)", 1, 30, key="mc_years",
                help="Must be a whole number of 12-month blocks; 10 years is the notebook's setting.")
    c[1].number_input("Initial investment (USD)", min_value=1_000, max_value=100_000_000, step=10_000, key="initial")
    years, initial = st.session_state.mc_years, st.session_state.initial
    n_months = 12 * years
    official_mc = s.is_official() and n_months == C.N_MONTHS
    c[2].markdown(
        f"<div style='padding-top:1.9rem;color:#475569;font-size:.9rem'>{C.N_SIM:,} paths · blocks of {C.BLOCK} "
        f"consecutive months · seed {C.SEED} · {'<b>official notebook setting</b>' if official_mc else 'user-defined setting'}"
        "</div>", unsafe_allow_html=True)

    summary, ahead, fans, terminal, dd, n_paths, _ = U.monte_carlo(**s.as_dict(), n_months=n_months)
    dd_label = [k for k in summary.index if k.startswith("Probability of a drawdown")][0]

    st.markdown("## Key outcomes")
    k = st.columns(4)
    sv, bv = summary[C.STRATEGY], summary[C.BENCHMARK]
    U.kpi(k[0], "Median end value", f"${sv['Median value of $1'] * initial:,.0f}",
          f"Benchmark: ${bv['Median value of $1'] * initial:,.0f}")
    U.kpi(k[1], "5th percentile (bad case)", f"${sv['5th percentile (bad case)'] * initial:,.0f}",
          f"Benchmark: ${bv['5th percentile (bad case)'] * initial:,.0f}")
    U.kpi(k[2], "P(drawdown worse than −15%)", f"{sv[dd_label]:.1%}", f"Benchmark: {bv[dd_label]:.1%}")
    U.kpi(k[3], "Strategy ends ahead", f"{ahead:.1%}", "of paired paths vs benchmark")

    st.markdown("## Fan chart")
    x = np.arange(n_months + 1) / 12
    fig = go.Figure()
    for n in PAIR:
        f = fans[n] * initial
        fig.add_scatter(x=x, y=f[95], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=x, y=f[5], mode="lines", line=dict(width=0), fill="tonexty", fillcolor=FILL[n],
                        name=f"{n}: 5th–95th percentile", hoverinfo="skip")
        fig.add_scatter(x=x, y=f[50], mode="lines", name=f"{n}: median",
                        line=dict(color=CH.color(n), width=2.4), hovertemplate="$%{y:,.0f}")
    fig.add_hline(y=initial, line=dict(color=CH.GREY, width=1))
    CH.layout(fig, "Portfolio value (USD)", "$,.0f", x_title="Years", height=420)
    CH.show(fig, "mc_fan")
    st.caption("90% of simulated paths lie inside each band. Bands overlap strongly: the two portfolios are close.")

    a, b = st.columns(2)
    with a:
        st.markdown("**Distribution of end values**")
        fig = go.Figure()
        for n in PAIR:
            fig.add_histogram(x=terminal[n] * initial, name=n, marker_color=CH.color(n), opacity=0.55,
                              nbinsx=60, histnorm="percent", hovertemplate="%{x:$,.0f}: %{y:.1f}%")
        fig.update_layout(barmode="overlay")
        CH.layout(fig, "% of paths", ".1f", x_title="End value (USD)", height=320, hover="closest")
        fig.update_xaxes(tickformat="$,.0f")
        CH.show(fig, "mc_terminal")
    with b:
        st.markdown("**Distribution of worst drawdowns**")
        fig = go.Figure()
        for n in PAIR:
            fig.add_histogram(x=dd[n], name=n, marker_color=CH.color(n), opacity=0.55, nbinsx=60,
                              histnorm="percent", hovertemplate="%{x:.1%}: %{y:.1f}%")
        fig.add_vline(x=-0.15, line=dict(color=CH.LOSS, dash="dash", width=1), annotation_text="−15%",
                      annotation_font_color=CH.LOSS)
        fig.update_layout(barmode="overlay")
        CH.layout(fig, "% of paths", ".1f", x_title="Worst drawdown within the horizon", height=320, hover="closest")
        fig.update_xaxes(tickformat=".0%")
        CH.show(fig, "mc_dd")

    st.markdown("## Summary table")
    tab = summary.copy()
    shown = pd.DataFrame(index=tab.index, columns=tab.columns, dtype=object)
    for row in tab.index:
        for col in tab.columns:
            v = tab.loc[row, col]
            shown.loc[row, col] = (f"{v:.1%}" if row.startswith(("Probability", "Median worst"))
                                   else f"{v:.2f}  (${v * initial:,.0f})")
    st.dataframe(shown, width="stretch")
    for line in I.mc_sentences(summary, ahead, dd_label):
        st.markdown(f"- {line}")
    out = tab.copy()
    out.loc["Strategy ends ahead of benchmark", C.STRATEGY] = ahead
    st.download_button("Download simulation summary (CSV)", out.to_csv(index_label="Measure"),
                       "balanceinvest_monte_carlo.csv", "text/csv")

    with st.expander("How the bootstrap works and what it cannot do", expanded=False):
        st.markdown(
            f"- Each path is built from {n_months // C.BLOCK} randomly drawn **blocks of {C.BLOCK} consecutive "
            "historical months** of the strategy's and benchmark's realised net returns.\n"
            "- **Paired:** the same months are drawn for both portfolios, so the comparison is like for like and "
            "the effect of the VIX rule (already in the realised returns) is kept.\n"
            "- Blocks keep the clustering of calm and stormy months *within* a year; dependence *across* block "
            "boundaries is broken.\n"
            "- It only reuses this history: it cannot produce a crisis worse than those already in the data, a "
            "decade of high inflation, or a long bond bear market. Structural changes are not modelled.\n"
            "- Values are **nominal**, before inflation and taxes. Not a forecast or guarantee.")

    U.academic_note(
        f"Random numbers: `np.random.RandomState({C.SEED})`, then for each of {C.N_SIM:,} paths "
        f"`randint(0, T − {C.BLOCK} + 1, {n_months // C.BLOCK})` — the same legacy generator and call sequence as "
        "the notebook's `np.random.seed` / `np.random.randint` loop, so the official setting reproduces the notebook "
        "exactly (verified in the tests). Max drawdown per path uses the starting $1 as the first peak. "
        f"Sample used: {pd.Timestamp(s.start):%b %Y}–{pd.Timestamp(s.end):%b %Y}.")
