"""Plotly chart theme shared by every page, using the prospectus palette.

Strategy = blue #2B63A6, official benchmark = gold #B58231, SPY = grey dotted, navy #0E2340 for accents.
Green/red are used only for gains/losses.
"""
import plotly.graph_objects as go
import streamlit as st

from src import config as C

STRAT, BENCH, NAVY_, TEXT = "#2B63A6", "#B58231", "#0E2340", "#1D2733"
INK, MUTED, FAINT, LINE2, GRID = STRAT, "#5E6875", "#9AA3AD", "#D4D9DF", "#E3E7EB"
POS, NEG = "#15803D", "#DC2626"
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

# backwards-compatible names used by the pages
NAVY = NAVY_
TEAL = INK
GOLD = BENCH
GREY = FAINT
SLATE = BLUE = MUTED
LOSS = NEG

COLORS = {C.STRATEGY: STRAT, C.BENCHMARK: BENCH, C.MARKET: FAINT}
DASH = {C.STRATEGY: "solid", C.BENCHMARK: "solid", C.MARKET: "dot"}
WIDTH = {C.STRATEGY: 2.2, C.BENCHMARK: 1.9, C.MARKET: 1.6}
FILL = {C.STRATEGY: "rgba(43,99,166,0.10)", C.BENCHMARK: "rgba(181,130,49,0.14)"}
DD_FILL = "rgba(217,179,112,0.25)"   # light gold, as in the prospectus drawdown chart


def color(name):
    return COLORS.get(name, MUTED)


def dash(name):
    return DASH.get(name, "dashdot")


def layout(fig, y_title=None, y_fmt=None, x_title=None, height=320, legend=True, hover="x unified"):
    fig.update_layout(
        template="none", height=height, hovermode=hover,
        font=dict(family=FONT, color=MUTED, size=11.5),
        margin=dict(l=4, r=8, t=8 if not legend else 30, b=4),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, title=None, font=dict(size=11.5, color=MUTED),
                    bgcolor="rgba(0,0,0,0)", itemwidth=30),
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, size=12, color=TEXT)),
    )
    fig.update_xaxes(title=x_title, showgrid=False, showline=False, zeroline=False, ticks="",
                     tickfont=dict(size=11, color=FAINT), title_font=dict(size=11.5, color=MUTED))
    fig.update_yaxes(title=y_title, tickformat=y_fmt, gridcolor=GRID, gridwidth=1, zeroline=False, showline=False,
                     ticks="", tickfont=dict(size=11, color=FAINT), title_font=dict(size=11.5, color=MUTED),
                     nticks=6)
    return fig


def show(fig, key):
    st.plotly_chart(fig, key=key, width="stretch",
                    config={"displayModeBar": False, "scrollZoom": False, "responsive": True})


def lines(frame, y_title=None, y_fmt=".2f", key=None, height=320, log=False, hover_fmt=None, x_title=None,
          legend=True):
    fig = go.Figure()
    for name, s in frame.items():
        fig.add_scatter(x=s.index, y=s, name=name, mode="lines",
                        line=dict(color=color(name), width=WIDTH.get(name, 1.6), dash=dash(name)),
                        hovertemplate="%{y:" + (hover_fmt or y_fmt) + "}<extra>" + name + "</extra>")
    layout(fig, y_title, y_fmt, x_title=x_title, height=height, legend=legend)
    if log:
        fig.update_yaxes(type="log")
    if key:
        show(fig, key)
    return fig


def bars(frame, y_title=None, y_fmt=".1%", key=None, height=300, category=True):
    fig = go.Figure()
    for name, s in frame.items():
        fig.add_bar(x=[str(i) for i in s.index] if category else s.index, y=s, name=name,
                    marker=dict(color=color(name), line=dict(width=0), cornerradius=3),
                    hovertemplate="%{y:" + y_fmt + "}<extra>" + name + "</extra>")
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.12)
    layout(fig, y_title, y_fmt, height=height)
    fig.update_yaxes(zeroline=True, zerolinecolor=LINE2, zerolinewidth=1)
    if category:
        fig.update_xaxes(type="category")
    if key:
        show(fig, key)
    return fig


def area(series, y_fmt=".0%", key=None, height=140, color_=STRAT, fill="rgba(43,99,166,0.08)", ref=None):
    """Compact filled line for small cards (e.g. allocation history)."""
    fig = go.Figure(go.Scatter(x=series.index, y=series, mode="lines", line=dict(color=color_, width=1.3),
                               fill="tozeroy", fillcolor=fill, name=series.name or "",
                               hovertemplate="%{y:" + y_fmt + "}<extra></extra>"))
    if ref is not None:
        fig.add_hline(y=ref, line=dict(color=FAINT, dash="dash", width=1))
    layout(fig, None, y_fmt, height=height, legend=False)
    fig.update_layout(margin=dict(l=0, r=0, t=4, b=0))
    if key:
        show(fig, key)
    return fig
