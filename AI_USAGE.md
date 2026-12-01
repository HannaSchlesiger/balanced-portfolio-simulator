# Use of generative AI in the BalanceInvest app

The strategy (SPY/IEI, the 40/60 benchmark, the VIX rule, the 20–60% limits, the cost assumption, the Monte Carlo
design) was defined by Group AZ in its submitted backtest. AI tools were used to **implement, test and present** that
strategy in the app. They were not asked to propose or optimise a strategy, and no parameter was changed to improve
results.

## Tools and purpose

| Phase | Tool | Purpose |
|---|---|---|
| Earlier versions | OpenAI Codex | First Streamlit interface, data validation, VIX explorer, simulator, bootstrap, tests (see history below) |
| Current version (Nov–Dec 2026) | Claude Code (Anthropic, model Claude Opus) | Audit of the app against the submitted backtest, refactoring into `src/` and `views/`, multi-page dashboard, robustness and Monte Carlo pages, tests, documentation, UI redesign |

## What Claude Code did

**Audit findings that were acted on**
- The previous app omitted several analyses of the submitted backtest (cost sensitivity and breakeven, signal-timing
  and limits checks, fixed-mix diagnostic, longer-history VFITX check, daily drawdowns, regression vs SPY, most Monte
  Carlo outputs). These were added by transcribing the backtest code.
- The previous app's stress periods (e.g. Oct 2007–Mar 2009, Feb–Mar 2020) were not part of the backtest. The app now
  shows the backtest's crisis years (2008, 2020, 2022) and labels its own stress windows as *defined for the app*.
- An unrelated earlier VT/BND prototype was removed from the repository (it remains in the Git history).

**Files created or modified:** `app.py`; `src/config.py`, `data.py`, `portfolio.py`, `metrics.py`, `robustness.py`,
`simulation.py`, `interpretations.py`, `reference.py`, `charts.py`; `views/*.py` (pages, `common.py`, `ui.py`,
`nav.py`); `tests/*` (test suite and reference transcript); `README.md`, `AI_USAGE.md`, `requirements*.txt`,
`pytest.ini`, `.streamlit/config.toml`. `assignment_model.py` and its tests were replaced by `src/` and the new tests.

**Financial calculations implemented or refactored:** allocation rule and lag (`equity_target`, `run`), backtest and
costs (`backtest`, `net_of_cost`), performance measures (`performance`, `alpha_beta_ir`, `tracking_error_ir`,
`max_drawdown`), cost sensitivity and breakeven, timing/limits variants, fixed mix, long history, daily wealth and the
bootstrap (same legacy RNG call sequence, vectorised arithmetic), all transcribed from the submitted backtest. The only
deliberate deviation: ratios with a zero denominator are shown as "–" instead of dividing by zero (never triggered in
the official case).

**Automated checks actually performed (30 Nov – 1 Dec 2026)**
- The backtest code was executed unchanged (outside Colab, locally with Python 3.12) on live Yahoo Finance and FRED
  data; every reported output matched the saved results at their reported precision. A full-precision copy of that
  run is in `tests/fixtures/reference_run_2026-11-30.json`.
- `pytest`: **50 passed, 0 failed**, including two live-data tests. The suite checks app = reference code on identical
  inputs (tolerance 1e-12), look-ahead safeguards, weight limits, costs, metrics (including a quantstats Sharpe
  cross-check), and bootstrap reproducibility.
- The app's reproducibility check compared 31 reported values with the live app: **31/31 matched**.
- All pages were rendered headlessly (Streamlit AppTest) for the official case, a modified scenario, a short sample
  and an invalid input, and inspected in a browser at 1280, 1440 and 1920 px and on a 375 px phone viewport.

**Not verified by the AI**
- The submitted backtest was not run in Google Colab in these sessions.
- After the latest pushes, only some pages of the deployed app were opened; the others were checked locally.
- No student review of the new code has been recorded yet.

## UI/UX redesign

The interface was redesigned (monochrome design system in `views/ui.py`, chart theme in `src/charts.py`, two-level
header in `views/nav.py`, all pages restyled; robustness moved into a tab of Risk Analytics; a crisis explorer and
deterministic overview insights were added). The calculation modules were not changed by the redesign. No design
reference image was received, so the layout follows the written brief only.

## Proposed disclosure text (for the group to review and amend truthfully)

> We used generative AI as a coding assistant for the optional app. OpenAI Codex built the first Streamlit
> version; Claude Code (Anthropic) audited it against our backtest, restructured the code, added the robustness and
> Monte Carlo pages, redesigned the interface and wrote automated tests. The strategy, its parameters and its
> interpretation are our own; the AI was not used to generate or optimise the strategy. We checked the outputs by
> [describe what the group actually did, e.g. reviewing the code in `src/`, running the tests, comparing the app's
> numbers with our backtest]. The group is responsible for all content.

Items to confirm before submission: who reviewed which files; whether the backtest was re-run in a fresh Colab
session; whether the instructors need to be informed of anything beyond the disclosure (the assignment asks groups to
consult instructors before using AI for strategy ideas or complete solutions — the strategy here came from the group,
but the group should judge whether the scope of AI coding help needs mentioning).

---

## History: earlier Codex disclosure (summarised)

OpenAI Codex adapted the group's existing backtest calculations into a Streamlit interface. It implemented dataset
validation, parameter controls, charts, explanations, tests and deployment preparation. The allocation rule, assets
and default assumptions were taken from the group's backtest. Codex compared the default sample of 237 monthly returns
and rounded results against the backtest's saved outputs (reference VIX, average equity weight, ending wealth, CAGR,
volatility, Sharpe ratio, maximum drawdown, alpha, beta, both information ratios) and the bootstrap's rounded median
ending wealth (1.81 and 1.86) and drawdown rates (21.2% and 44.0%). At that time 30 automated tests passed.
