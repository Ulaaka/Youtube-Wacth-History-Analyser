import plotly.express as px
import dash_bootstrap_components as dbc
from main.html_parser import category_mapping

DARK = False

THEME = {
    "template": "plotly_dark" if DARK else "plotly_white",
    "text": "#E4E6EB" if DARK else "#1F2937",
    "muted": "#9CA3AF" if DARK else "#6B7280",
    "grid": "rgba(255,255,255,0.08)" if DARK else "rgba(15,23,42,0.07)",
    "surface": "#242526" if DARK else "#FFFFFF",
    "empty": "#2E3136" if DARK else "#EEF1F5",
    "neutral": "#4B5563" if DARK else "#E5E7EB",
    "hover_border": "#3E4042" if DARK else "#E5E7EB",
    "chart_colors": [
        "#818CF8", "#22D3EE", "#FBBF24", "#34D399", "#FB7185",
        "#A78BFA", "#F472B6", "#2DD4BF", "#A3E635", "#FB923C",
    ] if DARK else [
        "#4F7CF0", "#2FB394", "#E9A23B", "#8B6FE8", "#EC6A93",
        "#2BB5D0", "#8CC152", "#F0864F", "#7B879C", "#B5739D",
    ],

    "sequential": (
        [[0, "#2F3354"], [1, "#818CF8"]]
        if DARK else [[0, "#CBD7FF"], [1, "#3B5BDB"]]
    ),
    "bar": "#60A5FA" if DARK else "#4F7CF0"
}

CHART_THEME = THEME
CHART_COLORS = THEME["chart_colors"]
SEQUENTIAL = THEME["sequential"]


# table style
TABLE_STYLE = dict(
    page_size=10,
    sort_action="native",
    style_table={"overflowX": "auto"},
    style_header={
        "backgroundColor": "var(--card-bg)",
        "color": "var(--text)",
        "fontWeight": "600",
        "border": "none",
        "borderBottom": "1px solid var(--border)",
    },
    style_data={
        "backgroundColor": "var(--card-bg)",
        "color": "var(--text)",
    },
    style_cell={
        "border": "none",
        "borderBottom": "1px solid var(--border)",
        "padding": "8px 12px",
        "textAlign": "left",
        "fontFamily": "inherit",
        "fontSize": "0.9rem",
        "maxWidth": 320,
        "overflow": "hidden",
        "textOverflow": "ellipsis",
    },
)


# timeline
TIMELINE_CENTRE = {
    "position": "absolute", "left": "50%", "top": 0, "bottom": 0,
    "width": "2px", "background": "#dee2e6", "transform": "translateX(-50%)",
}


# network
NETWORKS_STYLE = {
    "palette": px.colors.qualitative.Plotly + px.colors.qualitative.Set2,
    "edge_widths": [0.5, 1.0, 2.0, 3.5],
}


# calendar (heatmap)
MONTHS = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
]


# charts
CHART_FONT = "Inter, -apple-system, Segoe UI, Roboto, sans-serif"

# used for dot and bump charts to connect dots
NEUTRAL_LINE = "rgba(100,116,139,0.35)"


# one standard color settings for category and type
CATEGORY_COLORS = [
    "#3B6FD8", "#2BB3A3", "#7C6CE0", "#38BDF8", "#1E4E8C",
    "#5EEAD4", "#A78BFA", "#0E7490", "#93C5FD", "#4F46E5",
    "#14806F", "#C4B5FD", "#0284C7", "#67E8F9", "#6D4AAE",
    "#3F8F9F", "#818CF8", "#99D6C9", "#52708F", "#8FA8FF",
]
TYPE_COLORS = {
    "video": "#3B6FD8",
    "reel": "#2BB3A3",
    "unavailable": "#64748B",
}

COLOR_MAP = {
    name: CATEGORY_COLORS[i % len(CATEGORY_COLORS)]
    for i, name in enumerate(sorted(set(category_mapping.values())))
}

for name, color in TYPE_COLORS.items():
    COLOR_MAP[name] = color
    COLOR_MAP[name.capitalize()] = color



def polish_graph(fig, grid="y", show_legend=True, legend_title="", **layout):
    t = CHART_THEME

    base = dict(
        template=t["template"],
        colorway=CHART_COLORS,
        font=dict(family=CHART_FONT, size=12, color=t["muted"]),
        title=dict(font=dict(size=15, color=t["text"]), x=0, xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=64, b=40, l=48, r=24),
        legend=dict(
            orientation="h", x=0, y=1.02, yanchor="bottom",
            title_text=legend_title, font=dict(size=11),
        ),
        hoverlabel=dict(
            bgcolor=t["surface"],
            bordercolor=t["hover_border"],
            font=dict(family=CHART_FONT, size=12, color=t["text"]),
        ),
    )

    if not show_legend:
        base["showlegend"] = False

    base.update(layout)
    fig.update_layout(**base)

    axis = dict(
        showline=False,
        zeroline=False,
        ticks="",
        gridcolor=t["grid"],
        tickfont=dict(size=11, color=t["muted"]),
        title_font_size=11,
    )

    fig.update_xaxes(showgrid=grid in ("x", "both"), **axis)
    fig.update_yaxes(showgrid=grid in ("y", "both"), **axis)
    fig.update_coloraxes(
        colorbar=dict(
            thickness=10,
            outlinewidth=0,
            tickfont=dict(size=10),
        )
    )

    return fig


def style_graph(fig, height=None):
    """Style graph to sit in a card."""
    fig.update_layout(
        title_text="",
        height=height,
        margin=dict(l=8, r=8, t=32, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            y=1.02,
            yanchor="bottom",
            title_text="",
        ),
    )
    fig.update_xaxes(showgrid=False)

    return fig