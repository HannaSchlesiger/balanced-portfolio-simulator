# Use of generative AI in the BalanceInvest app

The strategy (target clients, SPY/IEI, the 40/60 benchmark, the VIX rule, the 20–60% limits, the cost
assumption, the Monte Carlo design) was defined by Group AZ in the notebook `FM_group_assignment_backtest_v5.ipynb`.
AI tools were used to **implement, test and present** that strategy in the app. They were not asked to propose
or optimise a strategy, and no parameter was changed to improve results.

## Tools and purpose

| Phase | Tool | Purpose |
|---|---|---|
| Earlier versions | OpenAI Codex | First Streamlit interface, data validation, VIX explorer, simulator, bootstrap, tests (see history below) |
| Current version (Nov 2026) | Claude Code (Anthropic, model Claude Opus) | Audit of app vs notebook, refactoring into `src/` and `views/`, eight-page dashboard, robustness and Monte Carlo pages, tests, documentation |

## What Claude Code did (current version)

**Audit findings that were acted on**
- The previous app omitted several notebook analyses (cost sensitivity and breakeven, signal-timing and limits
  checks, fixed-mix diagnostic, longer-history VFITX check, daily drawdowns, regression vs SPY, most Monte Carlo
  outputs). These were added by transcribing the notebook code.
- The previous app's stress periods (e.g. Oct 2007–Mar 2009, Feb–Mar 2020) were not from the notebook. The app now
  shows the notebook's crisis years (2008, 2020, 2022) and labels its own stress windows as *defined for the app*.
- An unrelated VT/BND prototype (`config.py`, `data_loader.py`, `portfolio.py`, `metrics.py`) was moved to `archive/`.

**Files created or modified:** `app.py`; `src/config.py`, `data.py`, `portfolio.py`, `metrics.py`, `robustness.py`,
`simulation.py`, `interpretations.py`, `notebook_reference.py`, `charts.py`; `views/*.py` (8 pages + `common.py`);
`tests/*` (new suite and notebook transcript); `README.md`, `AI_USAGE.md`, `requirements*.txt`, `pytest.ini`.
`assignment_model.py` and its tests were replaced by `src/` and the new tests.

**Financial calculations implemented or refactored:** allocation rule and lag (`equity_target`, `run`), backtest and
costs (`backtest`, `net_of_cost` — copied from notebook cell 14), performance measures (`performance`,
`alpha_beta_ir`, `tracking_error_ir`, `max_drawdown` — cell 18), cost sensitivity and breakeven (cells 37–38),
timing/limits variants (cell 40), fixed mix (cell 24), long history (cell 44), daily wealth (cell 47), bootstrap
(cell 50, same legacy RNG call sequence, vectorised arithmetic). The only deliberate deviation from the notebook:
ratios with a zero denominator return N/A instead of dividing by zero (never triggered in the official case).

**Automated checks actually performed (30 Nov 2026)**
- The notebook's code cells were executed unchanged (outside Colab, locally with Python 3.12) on live Yahoo Finance
  and FRED data; every printed output matched the saved notebook outputs at display precision. A full-precision
  copy of that run is in `tests/fixtures/notebook_run_2026-11-30.json`.
- `pytest`: **50 passed, 0 failed**, including two live-data tests. The suite checks app = notebook code on identical
  inputs (tolerance 1e-12), look-ahead safeguards, weight limits, costs, metrics (including a quantstats Sharpe
  cross-check), and bootstrap reproducibility.
- The app's Methodology page compared 31 notebook values with the live app: **31/31 matched**.
- All eight pages were rendered headlessly (Streamlit AppTest) for the official case, a modified scenario, a short
  sample and an invalid input; and inspected in a browser at 1440 × 900.

**Not verified by the AI**
- The deployed app at https://balanceinvest-fm.streamlit.app/ was **not** checked after these changes (they are not
  pushed yet).
- The notebook was not run in Google Colab in this session.
- Responsive layout on small screens was not tested in detail.
- No student review of the new code has been recorded yet.

## UI/UX redesign (30 Nov 2026, Claude Code)

The interface was redesigned (monochrome design system in `views/ui.py`, chart theme in `src/charts.py`, two-level
header in `views/nav.py`, all pages restyled; robustness moved into a tab of Risk Analytics; a crisis explorer and
deterministic overview insights were added). On the group's request, the app no longer mentions the group notebook;
the Methodology check is now called "Reproducibility check". The calculation modules (`src/data.py`, `portfolio.py`,
`metrics.py`, `robustness.py`, `simulation.py`, `config.py`) were not changed. Checks run afterwards: `pytest` 50 passed;
all seven pages rendered headlessly for the official case, a custom scenario and invalid input; the reproducibility
check reported 31/31 matches; pages inspected in a browser at 1280, 1440 and 1920 px and on a 375 px phone viewport.
No design reference image was received, so the layout follows the written brief only.

## Proposed disclosure text (for the group to review and amend truthfully)

> We used generative AI as a coding assistant for the optional app. OpenAI Codex built the first Streamlit
> version; Claude Code (Anthropic) audited it against our notebook, restructured the code, added the robustness and
> Monte Carlo pages and wrote automated tests. The strategy, its parameters and its interpretation are our own and
> are defined in our notebook; the AI was not used to generate or optimise the strategy. We checked the outputs by
> [describe what the group actually did, e.g. reviewing the code in `src/`, running the tests, comparing the app's
> numbers with our notebook]. The group is responsible for all content.

Items to confirm before submission: who reviewed which files; whether the notebook was re-run in a fresh Colab
session; whether the instructors need to be informed of anything beyond the disclosure (the assignment asks groups to
consult instructors before using AI for strategy ideas or complete solutions — the strategy here came from the group,
but the group should judge whether the scope of AI coding help needs mentioning).

---

## History: earlier Codex disclosure (kept unchanged)

OpenAI Codex adapted the group's existing v5 notebook calculations into a Streamlit interface. It implemented dataset
validation, parameter controls, charts, explanations, tests and deployment preparation. The allocation rule, assets
and default assumptions were taken from the group notebook. Codex compared the default sample of 237 monthly returns
and rounded results against the notebook's saved outputs (reference VIX, average equity weight, ending wealth, CAGR,
volatility, Sharpe ratio, maximum drawdown, alpha, beta, both information ratios) and the bootstrap's rounded median
ending wealth (1.81 and 1.86) and drawdown rates (21.2% and 44.0%). At that time 30 automated tests passed.
