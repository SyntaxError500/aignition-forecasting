"""Presentation layer for the Streamlit app (DEMO PATH ONLY).

One flat light surface, one accent, one real typeface (Inter), and a single
plotly styling helper so every chart reads like the same product. Imported only
by app.py — the scoring path never touches this.
"""

import streamlit as st

# --- palette -----------------------------------------------------------------
# Channel colours validated for colour-blind separation and >=3:1 contrast on a
# white surface (blue / emerald / orange). Colour follows the channel, always.
CHANNEL_COLORS = {"google": "#2a78d6", "meta": "#0f9d68", "microsoft": "#eb6834"}
ACCENT = "#2a78d6"

INK = {
    "ink": "#111827",      # primary text
    "ink2": "#4b5563",     # secondary text
    "muted": "#6b7280",    # axis labels, captions
    "line": "#e5e7eb",     # hairline borders
    "grid": "#eef0f2",     # chart gridlines
    "surface": "#ffffff",
    "surface2": "#f7f8fa",
    "band": "#9aa4b2",     # neutral for error bars / secondary marks
}

_FONT = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
    font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
    color: #111827;
}
.stApp { background: #ffffff; }

/* strip Streamlit chrome, incl. the coloured top decoration bar */
[data-testid="stDecoration"] { display: none; }
[data-testid="stToolbar"]   { display: none; }
[data-testid="stStatusWidget"] { visibility: hidden; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent; height: 0; }

/* consistent vertical rhythm */
.block-container { padding-top: 2.75rem; padding-bottom: 4rem; max-width: 1180px; }
[data-testid="stVerticalBlock"] { gap: 1.15rem; }

/* headings */
h1 { font-weight: 700; font-size: 1.75rem; letter-spacing: -0.021em; margin: 0 0 .2rem; }
h2 { font-weight: 600; font-size: 1.25rem; letter-spacing: -0.014em; }
h3 { font-weight: 600; font-size: 1.05rem; letter-spacing: -0.01em; margin: .4rem 0 .1rem; }
p.lede    { color: #4b5563; font-size: .98rem; line-height: 1.5; margin: 0 0 1.6rem; max-width: 66ch; }
p.subhelp { color: #6b7280; font-size: .85rem; line-height: 1.5; margin: 0 0 .7rem; max-width: 74ch; }

/* sidebar */
[data-testid="stSidebar"] { background: #f7f8fa; border-right: 1px solid #e5e7eb; }
[data-testid="stSidebar"] h2 { font-size: 1rem; }

/* metric cards */
[data-testid="stMetric"] {
    background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; padding: 1rem 1.15rem;
}
[data-testid="stMetricLabel"] p { color: #6b7280; font-size: .8rem; font-weight: 500; }
[data-testid="stMetricValue"] { color: #111827; font-weight: 600; font-size: 1.55rem; letter-spacing: -0.01em; }

/* tabs */
[data-baseweb="tab-list"] { gap: 1.4rem; border-bottom: 1px solid #e5e7eb; }
[data-baseweb="tab"] { font-weight: 500; color: #4b5563; padding: .5rem .1rem; }
[data-baseweb="tab"][aria-selected="true"] { color: #2a78d6; }
[data-baseweb="tab-highlight"] { background: #2a78d6; }

/* tables */
[data-testid="stDataFrame"] { border: 1px solid #e5e7eb; border-radius: 12px; }

/* buttons */
.stButton > button { border-radius: 8px; font-weight: 500; padding: .45rem 1.1rem; }
.stButton > button[kind="primary"] { background: #2a78d6; border: 1px solid #2a78d6; }
.stButton > button[kind="primary"]:hover { background: #1c5cab; border-color: #1c5cab; }

/* alert / info boxes: flat, hairline */
[data-testid="stAlert"] { border-radius: 10px; border: 1px solid #e5e7eb; box-shadow: none; }

/* the written-summary card */
[data-testid="stExpander"], .summary-card { border-radius: 12px; }
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def section(title: str, help_text: str | None = None) -> None:
    """Section heading with optional one-line explanation — uniform spacing."""
    st.markdown(f"<h3>{title}</h3>", unsafe_allow_html=True)
    if help_text:
        st.markdown(f"<p class='subhelp'>{help_text}</p>", unsafe_allow_html=True)


def channel_colors(names) -> list:
    return [CHANNEL_COLORS.get(str(n).lower(), ACCENT) for n in names]


def style_fig(fig, *, y_title=None, x_title=None, height=360,
              legend=False, hover="closest"):
    """Apply the shared product-chart look to a plotly figure."""
    fig.update_layout(
        font=dict(family=_FONT, size=13, color=INK["ink2"]),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=dict(l=8, r=14, t=12, b=8),
        height=height,
        hovermode=hover,
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=12, color=INK["ink2"])),
        colorway=list(CHANNEL_COLORS.values()),
        title=None,
    )
    fig.update_xaxes(
        title=dict(text=x_title, font=dict(size=12, color=INK["muted"])) if x_title else None,
        showgrid=False, zeroline=False, showline=True, linecolor=INK["line"],
        ticks="outside", tickcolor=INK["line"], ticklen=4,
        tickfont=dict(size=11, color=INK["muted"]),
    )
    fig.update_yaxes(
        title=dict(text=y_title, font=dict(size=12, color=INK["muted"])) if y_title else None,
        showgrid=True, gridcolor=INK["grid"], zeroline=False, showline=False,
        tickfont=dict(size=11, color=INK["muted"]),
    )
    return fig
