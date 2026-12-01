"""Methodology: data, formulas, safeguards, limitations and the reproducibility check."""
import pandas as pd
import streamlit as st

from src import charts as CH
from src import config as C
from src import reference as REF
from src.portfolio import Scenario
from views import common as U
from views import monte_carlo as MC
from views import ui


def render():
    ui.page_title("Methodology", "Data, formulas, safeguards and limitations, in one place.")
    off = U.official()
    d = U.market()

    ui.html("<div class='bi-steps'>"
            "<div class='bi-step'><div class='n'>OBSERVED</div><div class='t'>Historical results</div>"
            "<div class='b'>Official base case, Feb 2007 – Oct 2026.</div></div>"
            "<div class='bi-step'><div class='n'>RETROSPECTIVE</div><div class='t'>Robustness checks</div>"
            "<div class='b'>Other costs, signal timing, limits, VFITX 1994–2026. Designed after seeing the data.</div></div>"
            "<div class='bi-step'><div class='n'>HYPOTHETICAL</div><div class='t'>User-defined scenarios</div>"
            "<div class='b'>Anything changed in the Scenario Lab; marked “Custom scenario”.</div></div>"
            "<div class='bi-step'><div class='n'>SIMULATED</div><div class='t'>Bootstrap outlook</div>"
            "<div class='b'>Resampled history; an illustrative range, not a forecast.</div></div></div>")

    with ui.card("repro"):
        ui.card_header("Reproducibility check", "Official base case recomputed now from live data and compared with our "
                                                "reference results at their reported precision")
        t = U.perf_table(Scenario())
        _, be, *_ = U.robustness(**Scenario().as_dict())
        summary, ahead, fans, terminal, drawdowns, n_paths, _ = U.monte_carlo(
            **Scenario().as_dict(), n_months=C.N_MONTHS)
        rows = REF.compare(REF.app_values(off, t, be, summary, ahead))
        n_ok = sum(x[3] for x in rows)
        if n_ok == len(rows):
            ui.html(f"<div class='bi-ins'><div class='h'><span class='pos'>✓</span> All {len(rows)} reported values "
                    "reproduced</div><div class='b'>Every checked figure matches at its reported precision.</div></div>")
        else:
            ui.html(f"<div class='bi-ins'><div class='h'><span class='neg'>!</span> {len(rows) - n_ok} of {len(rows)} "
                    "values differ</div><div class='b'>This usually means Yahoo Finance or FRED revised historical "
                    "data; the methodology is unchanged.</div></div>")
        with st.expander("Show all compared values"):
            view = pd.DataFrame({"Reference": [x[1] for x in rows], "App (live data)": [x[2] for x in rows],
                                 "Match": ["<span class='pos'>✓</span>" if x[3] else "<span class='neg'>✗</span>" for x in rows]},
                                index=[x[0] for x in rows])
            ui.table(view, first_label="Quantity")

    initial = 100_000
    with ui.card("methodology-bootstrap"):
        ui.card_header("Bootstrap simulation",
                       f"Official base case · {C.N_MONTHS // 12} years · {n_paths:,} paired paths · "
                       f"{C.BLOCK}-month blocks · seed {C.SEED}")
        st.caption(f"Simulated portfolio value from {ui.usd(initial)}, with medians and 5th–95th percentile bands.")
        CH.show(MC.fan_chart(fans, C.N_MONTHS, initial), "methodology_fan")

    a, b = st.columns(2)
    with a, ui.card("methodology-terminal"):
        ui.card_header("End-value distribution", "Portfolio value at the end of each path")
        values = {name: paths * initial for name, paths in terminal.items()}
        CH.show(MC.distribution_chart(values, "$,.0f"), "methodology_terminal")
    with b, ui.card("methodology-drawdowns"):
        ui.card_header("Worst-drawdown distribution", "Deepest fall from a peak within each path")
        fig = MC.distribution_chart(drawdowns, ".0%")
        fig.add_vline(x=-0.15, line_color=CH.NEG, line_dash="dot",
                      annotation_text="−15%", annotation_font_color=CH.NEG)
        CH.show(fig, "methodology_drawdowns")

    a, b = st.columns(2)
    with a, ui.card("data"):
        ui.card_header("Data", f"{len(d.returns)} monthly returns · Feb 2007 – Oct 2026")
        view = pd.DataFrame({
            "Source": ["<a href='https://finance.yahoo.com/'>Yahoo Finance</a>",
                       "Yahoo Finance · <a href='https://www.cboe.com/tradable_products/vix/'>Cboe</a> index",
                       "<a href='https://fred.stlouisfed.org/series/TB3MS'>FRED TB3MS</a>",
                       "Yahoo Finance", "Yahoo Finance"],
            "Frequency": ["monthly", "daily from 1990", "monthly", "monthly", "daily"],
            "Use": ["total returns", "signal, 1990–2006 reference", "risk-free: % p.a. / 100 / 12",
                    "1994–2026 check only", "intramonth drawdowns only"]},
            index=["SPY, IEI", "^VIX", "3-month T-bill", "VFITX", "SPY, IEI daily"])
        ui.table(view, right=[], first_label="Series")
        st.caption(f"Reference VIX = mean of {C.VIX_REF_START[:4]}–{C.VIX_REF_END[:4]} monthly signals = {d.vix_ref:.2f}. "
                   "Simple returns P_t / P_{t−1} − 1. Fund fees (SPY 0.0945%, IEI 0.15% p.a.) are already inside the "
                   "adjusted prices and are not deducted again. Downloads are validated; on any gap the app shows an "
                   "error and never fills or invents data.")
    with b, ui.card("rule"):
        ui.card_header("Rule, timing and costs")
        st.latex(r"w^{target}_t=\operatorname{clip}\!\left(0.40\cdot\tfrac{\overline{VIX}_{1990\text{–}2006}}{VIX^{signal}_t},0.20,0.60\right),"
                 r"\quad w^{held}_{t+1}=w^{target}_t")
        st.latex(r"w^{drift}_t=\tfrac{w_t(1+R^{SPY}_t)}{1+R_t},\quad TO_t=2\,|w^{target}_t-w^{drift}_t|,\quad "
                 r"R^{net}_t=R_t-c\,TO_t(1+R_t)")
        st.caption("VIX signal = close one trading day before the month's last trading day. Trade at the last close; "
                   "hold during the next month. Turnover is two-sided (sold + bought). Costs hit the month of the trade; "
                   "the initial purchase is ignored for both portfolios. Benchmark: constant 40/60, rebalanced monthly.")

    with ui.card("metrics"):
        ui.card_header("Performance measures", "Monthly data; annualized with ×12 for means and ×√12 for standard deviations")
        st.latex(r"\bar R^{ann}=12\bar R,\quad CAGR=\Big(\prod_t(1+R_t)\Big)^{12/T}-1,\quad \sigma^{ann}=\sqrt{12}\,\sigma(R),"
                 r"\quad SR=\frac{12\,\overline{R-R^f}}{\sqrt{12}\,\sigma(R-R^f)}")
        st.latex(r"R_t-R^f_t=\alpha+\beta(R^b_t-R^f_t)+\varepsilon_t,\quad \alpha^{ann}=12\alpha,\quad "
                 r"t_\alpha=\frac{\alpha}{\sigma(\varepsilon)/\sqrt T},\quad IR^{TE}=\frac{12\,\overline{R-R^b}}{\sqrt{12}\,\sigma(R-R^b)},"
                 r"\quad IR^{reg}=\frac{12\alpha}{\sqrt{12}\,\sigma(\varepsilon)}")
        st.caption("Beta is not annualized. Maximum drawdown uses month-end wealth with the starting $1 as the first peak. "
                   "Undefined ratios are shown as –, never as zero. The alpha t-statistic ignores the estimation error "
                   f"of beta. Monte Carlo: {C.N_SIM:,} paths × {C.N_MONTHS} months, blocks of {C.BLOCK}, seed {C.SEED}, "
                   "paired draws, nominal values.")

    a, b = st.columns(2)
    with a, ui.card("safeguards"):
        ui.card_header("Safeguards")
        ui.insights([
            ("Look-ahead bias", "Addressed by construction",
             "The reference VIX uses 1990–2006 only; the signal is the previous day's close; weights are shifted one "
             "month. Automated tests check that changing future VIX values cannot change earlier weights."),
            ("Data integrity", "No synthetic fallbacks",
             "Every download is validated; incomplete data stops the app with a message instead of showing results."),
            ("Reproducibility", "Fixed seed, documented inputs",
             "The bootstrap uses seed 2270; exports include all assumptions needed to recompute the results."),
        ])
    with b, ui.card("limits"):
        ui.card_header("Limitations")
        ui.insights([
            ("Concentration", "Two US asset classes", "No international, credit, real-asset or inflation-linked exposure."),
            ("Stock-bond correlation", "Treasuries can fail", "When stocks and bonds fall together (2022) the bond side gives no shelter."),
            ("Survivorship & hindsight", "Designed with knowledge of 2008–2022",
             "Two large surviving ETFs; the 1994–2006 check only partly addresses hindsight."),
            ("Statistics & taxes", "Small, uncertain edge; pre-tax",
             "About 20 years and few crises; alpha is not significant. Returns are before taxes."),
        ])
