"""Plotly styling shared by every page. Each portfolio keeps one colour and dash style everywhere."""
import plotly.graph_objects as go
import streamlit as st

from src import config as C

NAVY = "#0B1F3A"
SLATE = "#475569"
MUTED = "#64748B"
GRID = "#E5EAF0"
LOSS = "#B42318"
TEAL = "#0F7C7A"
GOLD = "#B8862B"
GREY = "#8A94A3"
BLUE = "#5B6FA8"

COLORS = {C.STRATEGY: TEAL, C.BENCHMARK: GOLD, C.MARKET: GREY}
DASH = {C.STRATEGY: "solid", C.BENCHMARK: "solid", C.MARKET: "dot"}
WIDTH = {C.STRATEGY: 2.6, C.BENCHMARK: 2.2, C.MARKET: 1.4}


def color(name):
    return COLORS.get(name, BLUE)


def dash(name):
    return DASH.get(name, "dash")


def layout(fig, y_title=None, y_fmt=None, x_title=None, height=380, legend=True, hover="x unified"):
    fig.update_layout(
        template="plotly_white", height=height, hovermode=hover,
        font=dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", color=NAVY, size=13),
        margin=dict(l=8, r=12, t=36, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None) if legend else None,
        showlegend=legend,
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font_color=NAVY),
    )
    fig.update_xaxes(title=x_title, showgrid=False, linecolor=GRID, tickfont_color=SLATE)
    fig.update_yaxes(title=y_title, tickformat=y_fmt, gridcolor=GRID, zerolinecolor="#CBD5E1",
                     tickfont_color=SLATE)
    return fig


def show(fig, key):
    st.plotly_chart(fig, key=key, width="stretch",
                    config={"displaylogo": False, "scrollZoom": False,
                            "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
                            "toImageButtonOptions": {"format": "png", "filename": key, "scale": 2}})


def lines(frame, y_title, y_fmt=".2f", key=None, height=380, log=False, hover_fmt=None, x_title=None):
    fig = go.Figure()
    for name, s in frame.items():
        fig.add_scatter(x=s.index, y=s, name=name, mode="lines",
                        line=dict(color=color(name), width=WIDTH.get(name, 1.8), dash=dash(name)),
                        hovertemplate="%{y:" + (hover_fmt or y_fmt) + "}<extra>" + name + "</extra>")
    layout(fig, y_title, y_fmt, x_title=x_title, height=height)
    if log:
        fig.update_yaxes(type="log")
    if key:
        show(fig, key)
    return fig


def bars(frame, y_title, y_fmt=".1%", key=None, height=380, category=True):
    fig = go.Figure()
    for name, s in frame.items():
        fig.add_bar(x=[str(i) for i in s.index] if category else s.index, y=s, name=name,
                    marker=dict(color=color(name), line=dict(width=0)),
                    hovertemplate="%{y:" + y_fmt + "}<extra>" + name + "</extra>")
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    layout(fig, y_title, y_fmt, height=height)
    if key:
        show(fig, key)
    return fig
