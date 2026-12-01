"""BalanceInvest design system: tokens, global CSS and reusable HTML components.

Every page builds its UI from these helpers, so spacing, type and colour stay consistent.
Components only format numbers they are given; no financial value is created here.
"""
from html import escape

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------- tokens
# palette taken from the prospectus
BG, CARD, INK, MUTED, FAINT = "#F7F8FA", "#FFFFFF", "#1D2733", "#5E6875", "#9AA3AD"
NAVY, STRAT, BENCH = "#0E2340", "#2B63A6", "#B58231"
BORDER, SUBTLE, LINE2 = "#E3E7EB", "#F4F6F8", "#D4D9DF"
POS, POS_BG, NEG, NEG_BG = "#15803D", "#F0FDF4", "#DC2626", "#FEF2F2"

FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
:root {{ --navy:{NAVY}; --strat:{STRAT}; --bench:{BENCH}; --bg:{BG}; --card:{CARD}; --ink:{INK}; --muted:{MUTED}; --faint:{FAINT}; --border:{BORDER};
        --subtle:{SUBTLE}; --pos:{POS}; --posbg:{POS_BG}; --neg:{NEG}; --negbg:{NEG_BG}; }}
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp button, .stApp textarea,
.stApp select, .stApp table {{ font-family:{FONT}; }}
.stApp {{ background: var(--bg); color: var(--ink); }}
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], #MainMenu, footer {{ display:none !important; }}
.block-container {{ padding: 0.9rem 2.2rem 3rem 2.2rem; max-width: 1480px; }}
[data-testid="stVerticalBlock"] {{ gap: 0.75rem; }}
.stApp p, .stApp li {{ font-size: 14px; line-height: 1.55; color: var(--ink); }}
.stApp [data-testid="stCaptionContainer"] p {{ font-size: 12px; color: var(--muted); }}
.stApp h1, .stApp h2, .stApp h3 {{ color: var(--navy); letter-spacing: -0.01em; font-weight: 600; }}
.stApp a {{ color: var(--strat); }}
.num, .bi-table td, .bi-kpi .v {{ font-variant-numeric: tabular-nums; }}
.stApp .katex {{ font-size: 1.05em; }}

/* cards = keyed containers */
[class*="st-key-card"] {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 16px 18px 14px 18px; box-shadow: 0 1px 2px rgba(0,0,0,0.025); }}
[class*="st-key-card"] [data-testid="stVerticalBlock"] {{ gap: 0.55rem; }}

/* header */
.bi-top {{ display:flex; align-items:center; justify-content:space-between; padding: 4px 0 2px 0; }}
.bi-brand {{ display:flex; align-items:center; gap:10px; }}
.bi-logo {{ width:26px; height:26px; border-radius:7px; background: var(--navy); display:flex; align-items:center; justify-content:center; }}
.bi-word {{ font-size: 19px; font-weight: 500; color: var(--navy); letter-spacing:-0.015em; }}
.bi-sep {{ color: var(--border); font-size: 18px; }}
.bi-subbrand {{ font-size: 13px; color: var(--muted); }}
.bi-org {{ font-size: 12px; color: var(--muted); }}
.bi-rule {{ height:1px; background: var(--border); margin: 0 0 6px 0; }}
.bi-nav-active {{ display:inline-block; font-size: 14px; font-weight: 500; color: var(--navy); padding: 8px 2px 9px 2px;
    border-bottom: 2px solid var(--navy); white-space: nowrap; }}
[data-testid="stPageLink"] a {{ padding: 8px 2px 9px 2px !important; border-radius: 0 !important; background: transparent !important;
    border-bottom: 2px solid transparent; }}
[data-testid="stPageLink"] a p {{ font-size: 14px !important; color: var(--muted) !important; white-space: nowrap; }}
[data-testid="stPageLink"] a:hover p {{ color: var(--ink) !important; }}
.st-key-navlinks {{ overflow-x: auto; overflow-y: hidden; scrollbar-width: none; }}
.st-key-navlinks::-webkit-scrollbar {{ display: none; }}
.st-key-navlinks > div {{ flex-shrink: 0; width: auto !important; }}
.st-key-navlinks {{ align-items: center !important; }}
@media (min-width: 641px) {{ .st-key-navlinks {{ gap: 14px !important; }} }}
.st-key-navlinks [data-testid="stMarkdownContainer"] p {{ margin: 0; }}
.st-key-navlinks .bi-nav-active {{ line-height: 1.6; }}
.st-key-navlinks [data-testid="stPageLink"] a p {{ line-height: 1.6; }}
@media (max-width: 640px) {{ .stApp table.bi-table td:first-child {{ min-width: 150px; }} }}

/* buttons, inputs */
.stButton button, .stFormSubmitButton button, [data-testid="stPopover"] button, .stDownloadButton button {{
    border-radius: 9px; font-size: 13px; font-weight: 500; min-height: 34px; padding: 0 14px; box-shadow:none; }}
.stButton button[kind="secondary"], .stFormSubmitButton button[kind="secondaryFormSubmit"], [data-testid="stPopover"] button,
.stDownloadButton button {{ background: var(--card); border: 1px solid var(--border); color: var(--ink); }}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {{ background: var(--navy); border: 1px solid var(--navy); color:#fff; }}
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primaryFormSubmit"]:hover {{ background:#091830; }}
.stButton button[kind="primary"] p, .stFormSubmitButton button[kind="primaryFormSubmit"] p,
.stButton button[kind="primary"] span, .stFormSubmitButton button[kind="primaryFormSubmit"] span {{ color:#fff !important; }}
[data-testid="stWidgetLabel"] p {{ font-size: 12px !important; color: var(--muted) !important; }}
[data-baseweb="select"] > div, [data-testid="stNumberInputContainer"], .stTextInput input {{ border-radius: 9px !important; border-color: var(--border) !important;
    background: var(--card) !important; font-size: 13px; }}
[data-testid="stSegmentedControl"] button {{ font-size: 12px; min-height: 28px; padding: 0 10px; }}
[data-testid="stExpander"] details {{ border: 1px solid var(--border); border-radius: 12px; background: var(--card); }}
[data-testid="stExpander"] summary p {{ font-size: 13px; font-weight: 500; }}
[data-baseweb="tab-list"] {{ gap: 22px; border-bottom: 1px solid var(--border); }}
[data-baseweb="tab"] p {{ font-size: 13px; color: var(--muted); }}
[data-baseweb="tab"][aria-selected="true"] p {{ color: var(--ink); font-weight: 500; }}
[data-baseweb="tab-highlight"] {{ background: var(--ink) !important; height: 2px; }}
[data-testid="stForm"] {{ border: none; padding: 0; }}
[data-testid="stAlert"] {{ border-radius: 10px; }}

/* page titles */
.bi-title {{ font-size: 26px; font-weight: 600; letter-spacing: -0.02em; margin: 6px 0 0 0; color: var(--navy); line-height:1.2; }}
.bi-subtitle {{ font-size: 14px; color: var(--muted); margin: 4px 0 0 0; }}
.bi-section {{ font-size: 15px; font-weight: 600; color: var(--navy); margin: 14px 0 2px 0; }}
.bi-section-sub {{ font-size: 12px; color: var(--muted); margin: 0 0 4px 0; }}
.bi-chip {{ display:inline-flex; align-items:center; gap:6px; font-size: 11.5px; color: var(--muted); border: 1px solid var(--border);
    background: var(--card); border-radius: 999px; padding: 3px 10px; white-space: nowrap; max-width:100%; overflow:hidden; text-overflow: ellipsis; }}
.bi-dot {{ width:6px; height:6px; border-radius:50%; display:inline-block; }}

/* card header */
.bi-ch {{ display:flex; justify-content:space-between; align-items:flex-start; gap: 12px; }}
.stApp p.bi-ct, .bi-ct {{ font-size: 14.5px; font-weight: 600; color: var(--navy); margin:0; }}
.stApp p.bi-cs, .bi-cs {{ font-size: 12px; line-height: 1.4; color: var(--muted); margin: 2px 0 0 0; }}
.bi-pills {{ display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end; }}
.bi-pill {{ font-size: 11.5px; color: var(--muted); background: var(--subtle); border-radius: 7px; padding: 3px 8px; white-space:nowrap; }}
.bi-pill b {{ color: var(--ink); font-weight: 500; }}

/* KPI */
.bi-kpi-row {{ display: grid; grid-template-columns: repeat(var(--kpi-columns), minmax(0, 1fr));
    grid-auto-rows: 1fr; gap: 1rem; }}
.bi-kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px 13px 16px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.025); container-type: inline-size; }}
.bi-kpi .l {{ font-size: 12px; color: var(--muted); display:flex; justify-content:space-between; align-items:center; }}
.bi-kpi .v {{ font-weight: 500; color: var(--ink); letter-spacing: -0.02em; margin: 6px 0 6px 0; line-height:1.1; }}
.bi-kpi .s {{ font-size: 12px; color: var(--muted); display:flex; gap:8px; align-items:center; flex-wrap: wrap; }}
.bi-delta {{ font-size: 11.5px; font-weight: 500; border-radius: 6px; padding: 1px 6px; }}
.bi-delta.pos {{ color: var(--pos); background: var(--posbg); }}
.bi-delta.neg {{ color: var(--neg); background: var(--negbg); }}
.bi-delta.neu {{ color: var(--muted); background: var(--subtle); }}

/* tables */
.bi-table {{ width:100%; border-collapse: collapse; font-size: 13px; }}
.bi-table th {{ font-size: 11.5px; font-weight: 500; color: var(--faint); text-align:left; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space:nowrap; }}
.bi-table td {{ padding: 8px 8px; border-bottom: 1px solid #F0F0F0; color: var(--ink); vertical-align: middle; }}
.bi-table tr:last-child td {{ border-bottom: none; }}
.bi-table .r {{ text-align: right; white-space: nowrap; }}
.bi-table .m {{ color: var(--muted); }}
.bi-table td.note {{ color: var(--muted); font-size: 12px; }}
.bi-table tr.hl td {{ background: #FCFCFC; }}
.bi-wrap {{ overflow-x: auto; }}
.bi-bar {{ height: 4px; background: var(--subtle); border-radius: 3px; overflow:hidden; min-width: 60px; }}
.bi-bar > span {{ display:block; height:100%; background: var(--strat); border-radius: 3px; }}
.bi-bar.grey > span {{ background: var(--bench); }}
.bi-tk {{ display:inline-flex; align-items:center; justify-content:center; width:30px; height:30px; border-radius:8px; background: var(--subtle);
    border:1px solid var(--border); font-size: 10px; font-weight: 600; color: var(--ink); letter-spacing: 0.02em; }}
.bi-asset {{ display:flex; align-items:center; gap:10px; }}
.bi-asset .n {{ font-size: 13px; color: var(--ink); }}
.bi-asset .d {{ font-size: 11.5px; color: var(--muted); }}
.pos {{ color: var(--pos); }} .neg {{ color: var(--neg); }}

/* stat rows */
.bi-rows {{ display:flex; flex-direction:column; }}
.bi-row {{ display:flex; justify-content:space-between; align-items:center; padding: 8px 0; border-bottom: 1px solid #F0F0F0; gap: 10px; }}
.bi-row:last-child {{ border-bottom:none; }}
.bi-row .k {{ font-size: 13px; color: var(--ink); }}
.bi-row .k small {{ display:block; font-size: 11.5px; color: var(--muted); }}
.bi-row .val {{ font-size: 13.5px; color: var(--ink); font-variant-numeric: tabular-nums; text-align:right; white-space:nowrap; }}
.bi-row .val small {{ display:block; font-size: 11.5px; color: var(--muted); }}

/* insights */
.bi-ins {{ padding: 10px 0; border-bottom: 1px solid #F0F0F0; }}
.bi-ins:last-child {{ border-bottom: none; padding-bottom: 2px; }}
.bi-ins .c {{ font-size: 10.5px; letter-spacing: 0.08em; color: var(--faint); font-weight: 500; text-transform: uppercase; }}
.bi-ins .h {{ font-size: 13.5px; font-weight: 500; color: var(--ink); margin: 3px 0 2px 0; }}
.bi-ins .b {{ font-size: 12.5px; color: var(--muted); line-height: 1.5; }}

/* inline chart legend */
.bi-legend {{ display:flex; gap: 18px; flex-wrap: wrap; font-size: 12px; color: var(--muted); }}
.bi-legend > span {{ white-space: nowrap; display:inline-flex; align-items:center; }}
.bi-legend i {{ display:inline-block; width: 16px; margin-right: 6px; }}
.bi-legend b {{ color: var(--ink); font-weight: 500; margin-left: 6px; font-variant-numeric: tabular-nums; }}
/* big number inside card */
.bi-big {{ font-size: 26px; font-weight: 500; letter-spacing: -0.02em; color: var(--ink); font-variant-numeric: tabular-nums; }}
.bi-mini {{ display:flex; gap: 18px; flex-wrap: wrap; font-size: 12px; color: var(--muted); }}
.bi-mini > span {{ white-space: nowrap; }}
.bi-mini b {{ display:block; font-size: 14px; font-weight: 500; color: var(--ink); font-variant-numeric: tabular-nums; }}
.bi-steps {{ display:grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
.bi-step {{ border:1px solid var(--border); border-radius: 12px; padding: 12px 14px; background: var(--card); }}
.bi-step .n {{ font-size: 10.5px; letter-spacing: .08em; color: var(--faint); font-weight: 500; }}
.bi-step .t {{ font-size: 13.5px; font-weight: 500; margin: 4px 0 2px; }}
.bi-step .b {{ font-size: 12.5px; color: var(--muted); line-height:1.45; }}
.bi-acad {{ border: 1px dashed var(--border); border-radius: 12px; padding: 12px 14px; background: #FDFDFD; font-size: 12.5px; color: var(--muted); }}
.bi-acad .tag {{ font-size: 10.5px; letter-spacing: .08em; color: var(--faint); font-weight: 500; display:block; margin-bottom: 4px; }}
.bi-disc {{ font-size: 12px; color: var(--muted); border-left: 2px solid var(--border); padding: 2px 0 2px 10px; }}
@media (max-width: 1100px) {{ .bi-steps {{ grid-template-columns: repeat(2, 1fr); }} }}
@media (max-width: 640px) {{ .block-container {{ padding: 0.6rem 0.9rem 2rem; }} .bi-steps {{ grid-template-columns: 1fr; }}
  .bi-kpi-row {{ grid-template-columns: repeat(min(2, var(--kpi-columns)), minmax(0, 1fr)); gap: 0.6rem; }}
  .bi-kpi {{ padding: 11px 12px; }} .bi-kpi .s {{ font-size: 11px; }}
  .bi-kpi .s > span:not(.bi-delta) {{ display: block; width: 100%; }}
  .stApp .katex-display > .katex {{ font-size: 0.82em; }}
  .stApp table.bi-table th.note, .stApp table.bi-table td.note {{ display: none; }}
  .stApp table.bi-table .mob-note {{ display: block; }}
  .bi-table td, .bi-table th {{ padding: 7px 6px; }} }}
.bi-table .mob-note {{ display: none; font-size: 11.5px; color: var(--muted); line-height: 1.4; margin-top: 3px; }}
.stApp .katex-display {{ overflow-x: auto; overflow-y: hidden; padding: 2px 0; scrollbar-width: thin; }}
/* ---- polish: spacing, tables, controls, equal-height cards ---- */
.stApp [data-testid="stMarkdownContainer"]:has(.bi-kpi, .bi-ch, .bi-rows, .bi-wrap, .bi-legend, .bi-steps,
  .bi-title, .bi-subtitle, .bi-chip, .bi-table, .bi-big, .bi-mini, .bi-ins, .bi-disc, .bi-bar, .bi-brand, .bi-org,
  .bi-rule, .bi-nav-active, .bi-section) {{ margin-bottom: 0 !important; }}
.bi-subtitle {{ margin-bottom: 4px; }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child:has(> [class*="st-key-card"]) {{ flex: 1 1 auto; }}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:only-child > [class*="st-key-card"] {{ height: 100%; }}
/* Use the same three tracks for adjacent rows of Overview and Strategy cards. */
@media (min-width: 641px) {{
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]
      :is(.st-key-card-hold, .st-key-card-intel, .st-key-card-assets, .st-key-card-constraints, .st-key-card-curve)) {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }}
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]
      :is(.st-key-card-hold, .st-key-card-intel, .st-key-card-assets, .st-key-card-constraints, .st-key-card-curve))
      > [data-testid="stColumn"] {{
    width: 100%;
    min-width: 0;
  }}
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]
      :is(.st-key-card-hold, .st-key-card-constraints, .st-key-card-curve))
      > [data-testid="stColumn"]:has(:is(.st-key-card-perf, .st-key-card-rule, .st-key-card-curve)) {{
    grid-column: span 2;
  }}
}}
.stApp table.bi-table, .stApp table.bi-table th, .stApp table.bi-table td, .stApp table.bi-table tr {{
  border: none !important; background: transparent !important; }}
.stApp table.bi-table thead th {{ border-bottom: 1px solid var(--border) !important; }}
.stApp table.bi-table tbody td {{ border-bottom: 1px solid #F2F2F2 !important; }}
.stApp table.bi-table tbody tr:last-child td {{ border-bottom: none !important; }}
.stApp table.bi-table {{ margin: 4px 0 0 0; }}
.bi-ch {{ margin-bottom: 6px; }}
[data-testid="stButtonGroup"] [role="radiogroup"] {{ background: var(--subtle); border-radius: 9px; padding: 2px; gap: 2px; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] {{ min-height: 26px !important; height: 26px; padding: 0 11px !important;
  border: none !important; border-radius: 7px !important; background: transparent !important; box-shadow: none !important; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] p {{ font-size: 12px !important; color: var(--muted) !important; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {{ background: var(--card) !important;
  box-shadow: 0 1px 2px rgba(0,0,0,0.08) !important; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] p {{ color: var(--ink) !important; font-weight: 500; }}
.stApp .bi-kpi .v {{
  --kpi-max-size: 27px;
  font-size: min(var(--kpi-max-size), var(--kpi-fit-size));
  overflow-wrap: normal;
  white-space: nowrap;
}}
@media (max-width: 1100px) {{ .stApp .bi-kpi .v {{ --kpi-max-size: 24px; }} }}
@media (max-width: 640px) {{ .stApp .bi-kpi .v {{ --kpi-max-size: 21px; }} }}
@media (max-width: 360px) {{
  .bi-kpi-row {{ grid-template-columns: minmax(0, 1fr); }} }}
.bi-kpi .s {{ gap: 6px; }}
</style>
"""

LOGO = ("<svg width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2.4' "
        "stroke-linecap='round' stroke-linejoin='round'><path d='M3 17l6-6 4 4 8-8'/><path d='M14 7h7v7'/></svg>")


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def html(s):
    st.markdown(s, unsafe_allow_html=True)


# ----------------------------------------------------------------------------- formatting
def _minus(t):
    return t.replace("-", "−")


def pct(x, d=2, sign=False):
    if x is None or pd.isna(x):
        return "–"
    return _minus(f"{x:+.{d}%}" if sign else f"{x:.{d}%}")


def num(x, d=3, sign=False):
    if x is None or pd.isna(x):
        return "–"
    return _minus(f"{x:+.{d}f}" if sign else f"{x:.{d}f}")


def usd(x, d=0):
    return "–" if x is None or pd.isna(x) else f"${x:,.{d}f}"


def pp(x, d=2):
    return "–" if x is None or pd.isna(x) else _minus(f"{x * 100:+.{d}f} pp")


# ----------------------------------------------------------------------------- layout pieces
def page_title(title, subtitle=None, chip=None):
    s = f"<div class='bi-title'>{escape(title)}</div>"
    if subtitle:
        s += f"<div class='bi-subtitle'>{subtitle}</div>"
    html(s)
    if chip:
        html(chip)


def section(title, sub=None):
    html(f"<div class='bi-section'>{escape(title)}</div>" + (f"<div class='bi-section-sub'>{sub}</div>" if sub else ""))


def card(name):
    """Bordered white card. Usage: `with ui.card('perf'):` (names must be unique per page)."""
    return st.container(key=f"card-{name}")


def card_header(title, sub=None, pills=None):
    right = ""
    if pills:
        right = "<div class='bi-pills'>" + "".join(f"<span class='bi-pill'>{p}</span>" for p in pills) + "</div>"
    html(f"<div class='bi-ch'><div><p class='bi-ct'>{escape(title)}</p>"
         + (f"<p class='bi-cs'>{sub}</p>" if sub else "") + f"</div>{right}</div>")


def scenario_chip(official, text):
    color = POS if official else "#B45309"
    label = "Official base case" if official else "Custom scenario"
    if official:
        text = text.split(" · ")[0]
    return (f"<span class='bi-chip'><span class='bi-dot' style='background:{color}'></span>{label}"
            f"<span style='color:{FAINT}'>·</span>{escape(text)}</span>")


def delta_html(text, good):
    cls = "neu" if good is None else ("pos" if good else "neg")
    return f"<span class='bi-delta {cls}'>{escape(text)}</span>"


def kpi(label, value, sub=None, delta=None, good=None):
    d = delta_html(delta, good) if delta else ""
    s = f"<span>{sub}</span>" if sub else ""
    return (f"<div class='bi-kpi'><div class='l'><span>{escape(label)}</span></div>"
            f"<div class='v'>{escape(value)}</div>"
            f"<div class='s'>{d}{s}</div></div>")


def kpi_row(items):
    """Render equal-sized cards with a shared font size based on the longest value."""
    longest_value = max(len(item["value"]) for item in items)
    fit_size = 145 / max(1, longest_value)
    cards = "".join(kpi(**item) for item in items)
    html(f"<div class='bi-kpi-row' style='--kpi-columns:{len(items)}; --kpi-fit-size:{fit_size:.2f}cqw'>"
         f"{cards}</div>")


def table(df, right=None, notes=None, first_label=None, highlight=None):
    """Render a DataFrame of already-formatted strings. Index becomes the first column.

    right: columns to right-align (default: all except the index); notes: columns styled as muted text.
    """
    right = set(df.columns if right is None else right)
    notes = set(notes or [])
    head = f"<th>{escape(first_label or (df.index.name or ''))}</th>" + "".join(
        f"<th class='{'r' if c in right else ('note' if c in notes else '')}'>{escape(str(c))}</th>" for c in df.columns)
    rows = []
    for idx, r in df.iterrows():
        cls = " class='hl'" if highlight and idx in highlight else ""
        # on phones the note columns are hidden and their text is shown under the row label instead
        mob = "".join(f"<div class='mob-note'>{r[c]}</div>" for c in df.columns if c in notes and r[c])
        cells = f"<td>{idx}{mob}</td>"
        for c in df.columns:
            v = r[c]
            v = "–" if v is None or (isinstance(v, float) and pd.isna(v)) else v
            k = "r" if c in right else ("note" if c in notes else "")
            cells += f"<td class='{k}'>{v}</td>"
        rows.append(f"<tr{cls}>{cells}</tr>")
    html(f"<div class='bi-wrap'><table class='bi-table'><thead><tr>{head}</tr></thead>"
         f"<tbody>{''.join(rows)}</tbody></table></div>")


def bar(share, grey=False):
    share = max(0.0, min(1.0, float(share)))
    return f"<div class='bi-bar{' grey' if grey else ''}'><span style='width:{share * 100:.1f}%'></span></div>"


def rows(items):
    """items: list of (label, sublabel, value, subvalue) -> aligned stat rows."""
    out = []
    for label, sublabel, value, subvalue in items:
        k = escape(label) + (f"<small>{sublabel}</small>" if sublabel else "")
        v = value + (f"<small>{subvalue}</small>" if subvalue else "")
        out.append(f"<div class='bi-row'><div class='k'>{k}</div><div class='val'>{v}</div></div>")
    html("<div class='bi-rows'>" + "".join(out) + "</div>")


def insights(items):
    html("".join(f"<div class='bi-ins'><div class='c'>{escape(c)}</div><div class='h'>{escape(h)}</div>"
                 f"<div class='b'>{escape(b)}</div></div>" for c, h, b in items))


def signed(x, text, higher_is_better=True):
    """Colour a value green/red by whether it is favourable."""
    if x is None or pd.isna(x) or abs(x) < 1e-12:
        return f"<span class='m'>{text}</span>"
    good = (x > 0) == higher_is_better
    return f"<span class='{'pos' if good else 'neg'}'>{text}</span>"



def disclaimer(text):
    html(f"<div class='bi-disc'>{text}</div>")
