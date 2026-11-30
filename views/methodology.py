"""Page 8 - Methodology & Transparency."""
import pandas as pd
import streamlit as st

from src import config as C
from src import notebook_reference as NR
from src.portfolio import Scenario
from views import common as U


def render():
    U.page_header("Methodology & Transparency", "Data, formulas, safeguards and limitations, in one place.")
    off = U.official()
    d = U.market()

    st.markdown("## What kind of number am I looking at?")
    cols = st.columns(4)
    kinds = [("Observed historical results", "Official base case, Feb 2007 – Oct 2026, exactly as in the notebook."),
             ("Retrospective robustness checks", "Other costs, signal timing, limits, VFITX 1994–2026. Designed "
                                                 "after seeing the data."),
             ("User-defined scenarios", "Any change in the Scenario Lab. Hypothetical; labelled in amber."),
             ("Bootstrap simulations", "Resampled history; an illustrative range, not a forecast.")]
    for c, (h, t) in zip(cols, kinds):
        c.markdown(f"<div class='bi-step'><div class='n'>{h.upper()}</div>{t}</div>", unsafe_allow_html=True)

    st.markdown("## Notebook consistency check")
    st.caption("Official base case recomputed now from live data and compared with the values printed in the "
               "submitted notebook (FM_group_assignment_backtest_v5.ipynb) at the notebook's display precision.")
    t = U.perf_table(Scenario())
    _, be, *_ = U.robustness(**Scenario().as_dict())
    summary, ahead, *_ = U.monte_carlo(**Scenario().as_dict(), n_months=C.N_MONTHS)
    rows = NR.compare(NR.app_values(off, t, be, summary, ahead))
    n_ok = sum(r[3] for r in rows)
    if n_ok == len(rows):
        st.success(f"All {len(rows)} checked values match the notebook at its display precision.",
                   icon=":material/check_circle:")
    else:
        st.warning(f"{len(rows) - n_ok} of {len(rows)} values differ from the notebook's printed outputs. "
                   "This usually means Yahoo Finance or FRED revised historical data; the methodology is unchanged.",
                   icon=":material/warning:")
    with st.expander("Show all compared values", expanded=U.academic()):
        st.dataframe(pd.DataFrame(rows, columns=["Quantity", "Notebook", "App (live data)", "Match"]),
                     hide_index=True, width="stretch")

    st.markdown("## Data")
    st.markdown(f"""
| Series | Source | Frequency | Use |
|---|---|---|---|
| SPY, IEI | [Yahoo Finance](https://finance.yahoo.com/) via `yfinance`, `auto_adjust=True` | monthly closes | total returns (distributions reinvested, fund fees already inside prices) |
| ^VIX | Yahoo Finance; index by [Cboe](https://www.cboe.com/tradable_products/vix/) | daily closes from 1990 | signal and 1990–2006 reference |
| TB3MS | [FRED](https://fred.stlouisfed.org/series/TB3MS), public CSV | monthly average, % p.a. | risk-free rate: TB3MS / 100 / 12 |
| VFITX | Yahoo Finance | monthly | longer-history check only |
| SPY, IEI daily | Yahoo Finance | daily | intramonth drawdown check only |

**Sample.** Price data from {C.START} to {C.END} (exclusive) → first return Feb 2007, last Oct 2026,
{len(d.returns)} monthly returns. Reference VIX = mean of {C.VIX_REF_START[:4]}–{C.VIX_REF_END[:4]} monthly
signals = **{d.vix_ref:.2f}**. Simple returns $R_t = P_t/P_{{t-1}} - 1$ (a portfolio's simple return is exactly the
weighted average of its assets'). ETF management fees (SPY 0.0945%, IEI 0.15% p.a.) are already deducted
inside the fund prices and are **not** deducted again.

**Missing data.** Every download is validated (all tickers present, no missing or non-positive closes, a full
1990–2006 VIX history, a T-bill rate for every month). If a check fails, the app shows an error and no
results; it never fills gaps or substitutes invented data.
""")

    st.markdown("## Allocation rule and timeline")
    st.latex(r"w^{target}_t=\operatorname{clip}\!\left(0.40\cdot\frac{\overline{VIX}_{1990\text{–}2006}}{VIX^{signal}_t},"
             r"\,0.20,\,0.60\right),\qquad w^{held}_{t+1}=w^{target}_t")
    st.markdown("$VIX^{signal}_t$ = close one trading day before the last trading day of month *t* "
                "(`vix_daily.shift(1).resample('MS').last()`). Trade at the last close of month *t*; hold during "
                "*t+1*. Benchmark: constant 40% SPY / 60% IEI, rebalanced to 40/60 every month-end.")

    st.markdown("## Transaction costs")
    st.latex(r"R_t = w_t R^{SPY}_t + (1-w_t)R^{IEI}_t,\quad "
             r"w^{drift}_t=\frac{w_t(1+R^{SPY}_t)}{1+R_t},\quad TO_t = 2\,|w^{target}_t-w^{drift}_t|")
    st.latex(r"R^{net}_t = R_t - c\cdot TO_t\cdot(1+R_t),\qquad c = 10\text{ bp}")
    st.markdown("Turnover is **two-sided** (value sold + value bought, as a share of month-end value). The factor "
                "$(1+R_t)$ converts it to a cost per dollar invested at the start of the month. Costs hit the month "
                "of the trade. The initial purchase is ignored for both portfolios.")

    st.markdown("## Performance measures")
    st.latex(r"\bar R^{ann}=12\,\bar R,\quad CAGR=\Big(\prod_t(1+R_t)\Big)^{12/T}-1,\quad "
             r"\sigma^{ann}=\sqrt{12}\,\sigma(R),\quad SR=\frac{12\,\overline{R-R^f}}{\sqrt{12}\,\sigma(R-R^f)}")
    st.latex(r"R_t-R^f_t=\alpha+\beta\,(R^b_t-R^f_t)+\varepsilon_t,\quad \alpha^{ann}=12\alpha,\quad "
             r"\beta \text{ not annualized},\quad t_\alpha=\frac{\alpha}{\sigma(\varepsilon)/\sqrt T}")
    st.latex(r"IR^{TE}=\frac{12\,\overline{R-R^b}}{\sqrt{12}\,\sigma(R-R^b)}\ \text{(headline)},\qquad "
             r"IR^{reg}=\frac{12\,\alpha}{\sqrt{12}\,\sigma(\varepsilon)}")
    st.markdown("Maximum drawdown: largest fall of month-end wealth from its running peak, with the starting $1 as the "
                "first peak. Undefined ratios (zero denominator) are shown as **N/A**, never as zero. The alpha "
                "t-statistic ignores the estimation error of beta and should be read as approximate.")

    st.markdown("## Monte Carlo")
    st.markdown(f"{C.N_SIM:,} paths × {C.N_MONTHS} months, {C.N_MONTHS // C.BLOCK} blocks of {C.BLOCK} consecutive "
                f"historical months each, seed {C.SEED}, paired draws for strategy and benchmark, realised net "
                "returns. Nominal values. See the Monte Carlo page for limitations.")

    st.markdown("## Safeguards and limitations")
    a, b = st.columns(2)
    a.markdown("""
**Look-ahead bias — addressed**
- Reference VIX uses 1990–2006 only, before the sample starts.
- Signal = previous trading day's close; weights are `shift(1)`-ed, so a month-end signal never touches that month's return.
- Automated tests check that changing *future* VIX values cannot change earlier weights.

**Survivorship bias.** SPY and IEI are two large surviving ETFs. Appropriate for an investable strategy today,
but silent about markets or funds that did worse.

**Hindsight bias.** Every rule input is known in advance, but the rule was designed by people who know 2008–2022.
The 1994–2006 check only partly addresses this.
""")
    b.markdown("""
**Concentration.** Two US assets: large-cap stocks and intermediate Treasuries. No international, credit,
real-asset or inflation-linked exposure.

**Stock-bond correlation.** When stocks and bonds fall together (2022), the bond side gives no shelter.

**Taxes.** Returns are before taxes; designed for tax-advantaged retirement accounts (IRA, 401(k)), where
the higher turnover triggers no capital-gains tax.

**Statistical uncertainty.** About 20 years of data, few crises; alpha is not statistically significant and the
Sharpe difference is small.
""")

    st.markdown("## Project")
    st.markdown(f"{C.COURSE} · **Group {C.GROUP}**: {', '.join(C.MEMBERS)}.  \n"
                f"Live app: [{C.APP_URL}]({C.APP_URL}) · Source code: [{C.REPO_URL}]({C.REPO_URL})  \n"
                "Educational project. Not personalised investment advice.")
