"""Shared state, caching and small UI helpers. Financial logic lives in `src/`, not here."""
import json

import numpy as np
import pandas as pd
import streamlit as st

from src import config as C
from src import data as D
from src import metrics as M
from src import portfolio as P
from src import robustness as R
from src import simulation as SIM

# session-state keys of the scenario controls, with the official defaults (percent / bp units)
DEFAULTS = {"sc_base": 40, "sc_wmin": 20, "sc_wmax": 60, "sc_cost": 10.0,
            "sc_start": "2007-02", "sc_end": "2026-10", "sc_signal": "previous_day",
            "sc_matched": False, "initial": 100_000, "mc_years": 10, "academic": False}

PRESETS = {
    "Official academic base case": {},
    "Higher transaction costs (50 bp)": {"sc_cost": 50.0},
    "Lower transaction costs (5 bp)": {"sc_cost": 5.0},
    "More restrictive limits (30–50%)": {"sc_wmin": 30, "sc_wmax": 50},
    "Unconstrained long-only (0–100%)": {"sc_wmin": 0, "sc_wmax": 100},
    "Delayed VIX signal (one month older)": {"sc_signal": "one_month_delay"},
}


def init_state():
    """Create missing keys and keep widget values alive when the user switches pages."""
    for k, v in DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = v
        else:
            st.session_state[k] = st.session_state[k]


def apply_preset(name):
    for k in ("sc_base", "sc_wmin", "sc_wmax", "sc_cost", "sc_start", "sc_end", "sc_signal"):
        st.session_state[k] = DEFAULTS[k]
    st.session_state.update(PRESETS[name])


def reset_official():
    apply_preset("Official academic base case")
    st.session_state["sc_matched"] = False


def scenario():
    s = st.session_state
    return P.Scenario(base=s.sc_base / 100, w_min=s.sc_wmin / 100, w_max=s.sc_wmax / 100,
                      cost_bps=float(s.sc_cost), start=s.sc_start, end=s.sc_end, signal=s.sc_signal)


def checked_scenario():
    """Active scenario; stops the page with a clear message if the inputs are invalid."""
    s = scenario()
    problems = P.validate(s, market().returns.index)
    if problems:
        for p in problems:
            st.error(p)
        st.info("Fix the inputs in the Interactive Scenario Lab, or reset to the official base case.")
        st.button("Reset to official base case", on_click=reset_official, key="fix_reset")
        st.stop()
    return s


def academic():
    return bool(st.session_state.get("academic"))


# ---------------------------------------------------------------- cached data and results
@st.cache_data(ttl=12 * 3600, show_spinner="Downloading Yahoo Finance and FRED data…")
def market():
    return D.load_market_data()


@st.cache_data(ttl=12 * 3600, show_spinner="Downloading daily SPY and IEI prices…")
def daily_returns():
    return D.load_daily_returns()


@st.cache_data(ttl=12 * 3600, show_spinner="Downloading SPY and VFITX since 1993…")
def long_inputs():
    return D.load_long_history(market().tbill)


@st.cache_data(max_entries=64, show_spinner=False)
def _run(base, w_min, w_max, cost_bps, start, end, signal, matched):
    s = P.Scenario(base, w_min, w_max, cost_bps, start, end, signal)
    return P.run(market(), s, matched_static=matched)


def run(s: P.Scenario, matched=False):
    return _run(**s.as_dict(), matched=matched)


def official():
    return run(P.Scenario())


@st.cache_data(max_entries=32, show_spinner=False)
def table(base, w_min, w_max, cost_bps, start, end, signal, matched=False):
    r = _run(base, w_min, w_max, cost_bps, start, end, signal, matched)
    return M.performance_table(r.returns, r.rf)


def perf_table(s: P.Scenario, matched=False):
    return table(**s.as_dict(), matched=matched)


@st.cache_data(max_entries=16, show_spinner="Running 10,000 bootstrap paths…")
def monte_carlo(base, w_min, w_max, cost_bps, start, end, signal, n_months):
    r = _run(base, w_min, w_max, cost_bps, start, end, signal, False)
    sim, idx = SIM.paired_bootstrap(r.returns[[C.STRATEGY, C.BENCHMARK]], n_months=n_months)
    summary, ahead = SIM.summary(sim)
    fans = {k: SIM.fan(v["paths"]) for k, v in sim.items()}
    terminal = {k: v["paths"][:, -1] for k, v in sim.items()}
    dd = {k: v["max_dd"] for k, v in sim.items()}
    same_idx = True  # both portfolios are indexed by the same `idx` array by construction
    return summary, ahead, fans, terminal, dd, int(idx.shape[0]), same_idx


@st.cache_data(max_entries=16, show_spinner="Running robustness backtests…")
def robustness(base, w_min, w_max, cost_bps, start, end, signal):
    s = P.Scenario(base, w_min, w_max, cost_bps, start, end, signal)
    r = _run(base, w_min, w_max, cost_bps, start, end, signal, False)
    cost_tab = R.cost_sensitivity(r)
    be = R.breakeven_cost(r)
    timing, held = R.timing_and_bounds(market(), s)
    w_avg, fixed_tab, _ = R.fixed_mix(market(), r)
    return cost_tab, be, timing, held, w_avg, fixed_tab


@st.cache_data(max_entries=8, show_spinner="Computing the equity-limit grid…")
def grid(base, w_min, w_max, cost_bps, start, end, signal):
    s = P.Scenario(base, w_min, w_max, cost_bps, start, end, signal)
    return R.bounds_grid(market(), s)


@st.cache_data(max_entries=8, show_spinner="Rebuilding daily portfolio values…")
def daily_paths(base, w_min, w_max, cost_bps, start, end, signal):
    r = _run(base, w_min, w_max, cost_bps, start, end, signal, False)
    d = daily_returns()
    const = pd.Series(C.W_BASE, index=r.returns.index)
    s_path = P.daily_wealth(d, r.returns.index, r.w_held, r.turnover[C.STRATEGY], r.scenario.cost)
    b_path = P.daily_wealth(d, r.returns.index, const, r.turnover[C.BENCHMARK], r.scenario.cost)
    return pd.DataFrame({C.STRATEGY: s_path, C.BENCHMARK: b_path})


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def long_history_results():
    returns, rf = long_inputs()
    return R.long_history(returns, rf, market().signal)


# ---------------------------------------------------------------- UI helpers
def page_header(title, subtitle=None):
    st.markdown(f"<div class='bi-eyebrow'>BalanceInvest</div><h1 class='bi-title'>{title}</h1>",
                unsafe_allow_html=True)
    if subtitle:
        st.markdown(f"<p class='bi-sub'>{subtitle}</p>", unsafe_allow_html=True)


def scenario_banner(s: P.Scenario):
    if s.is_official():
        st.markdown("<div class='bi-badge bi-official'>Official academic base case · matches notebook v5</div>",
                    unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='bi-badge bi-custom'>User-defined hypothetical scenario · {s.describe()}</div>",
                    unsafe_allow_html=True)


def pct(x, d=2):
    return "N/A" if x is None or pd.isna(x) else f"{x:.{d}%}"


def num(x, d=3):
    return "N/A" if x is None or pd.isna(x) else f"{x:.{d}f}"


def kpi(col, label, value, ref_text, delta=None, inverse=False, help=None):
    with col.container(border=True):
        st.metric(label, value, delta=delta, delta_color="inverse" if inverse else "normal", help=help)
        st.caption(ref_text)


def academic_note(md):
    if academic():
        with st.container(border=True):
            st.markdown("<span class='bi-acad'>ACADEMIC VIEW</span>", unsafe_allow_html=True)
            st.markdown(md)


def metadata(s: P.Scenario, extra=None):
    d = {"app": "BalanceInvest", "course": C.COURSE, "group": C.GROUP,
         "scenario": s.as_dict(), "official_base_case": s.is_official(),
         "benchmark": "40% SPY / 60% IEI, rebalanced monthly, same cost rate",
         "data": "Yahoo Finance (auto_adjust=True) SPY, IEI, ^VIX; FRED TB3MS",
         "vix_reference_period": f"{C.VIX_REF_START} to {C.VIX_REF_END}",
         "turnover_convention": "two-sided: value bought + value sold, share of month-end value",
         "downloaded": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")}
    if extra:
        d.update(extra)
    return json.dumps(d, indent=2, default=str)


def sample_months():
    return [d.strftime("%Y-%m") for d in market().returns.index]


def ann_turnover(series):
    return 12 * series.mean()


def nan_to_none(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else x
