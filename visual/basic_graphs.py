import textwrap
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from .theme import CHART_COLORS, CHART_THEME, COLOR_MAP, polish_graph


def create_horizontal_bar_graph(df, x, y, custom_data = None, **kw):
    t = CHART_THEME
    d = df.assign(Rank=[f"#{i + 1}" for i in range(len(df))])

    fig = px.bar(
        d,
        x=x,
        y="Rank",
        orientation="h",
        hover_name=y,
        custom_data = custom_data,
        **kw,
    )

    fig.update_traces(
        marker_cornerradius=0,
        marker_line_width=0,
        marker_color=t["bar"],
        texttemplate="%{x:,.3~s}",
        textposition="outside",
        cliponaxis=False,
        textfont=dict(size=10, color=t["muted"]),
    )

    polish_graph(
        fig, grid="x", bargap=0.3,
        height=26 * len(d) + 110,
        margin=dict(t=60, b=40, l=40, r=20),
    )

    fig.update_yaxes(autorange="reversed", title=None, tickfont_size=10)
    fig.update_xaxes(domain=[0, 0.45], title=None, tickfont_size=10)

    for label, title in zip(d["Rank"], d[y]):
        fig.add_annotation(
            x=0.48, xref="paper", xanchor="left",
            y=label, yref="y",
            text=textwrap.shorten(str(title), width=70, placeholder=" …"),
            font=dict(size=11, color=t["text"]),
            showarrow=False,
        )

    return fig


def create_line_graph(graph_df, chosen, title=None):
    figure = px.line(
        graph_df,
        markers=True,
        title=title or "",
        line_shape="spline",
        color_discrete_map=COLOR_MAP,
        color_discrete_sequence=CHART_COLORS,
        labels={"Hour": "Hour", "value": "Count", "variable": chosen},
    )

    figure.update_traces(
        line=dict(width=2.5, smoothing=0.2),
        marker=dict(size=6, line=dict(width=1.5, color=CHART_THEME["surface"])),
    )

    polish_graph(figure, grid="y", legend_title=chosen, hovermode="x unified")
    figure.update_xaxes(tickmode="linear", dtick=1)
    figure.update_yaxes(rangemode="tozero")

    return figure


def create_stacked_bar_graph(
    graph_df, chosen, x_axis, y_axis, hover, generic=True, title=None
):
    hover = hover if isinstance(hover, list) else [hover]
    order = x_axis if generic else y_axis

    figure = px.bar(
        graph_df,
        x=x_axis,
        y=y_axis,
        color=chosen,
        title=title or "",
        barmode="stack",
        hover_data=hover,
        color_discrete_map=COLOR_MAP,
        color_discrete_sequence=CHART_COLORS,
        category_orders={x_axis: sorted(graph_df[order].unique())},
    )

    figure.update_xaxes(type="category")
    figure.update_traces(marker_cornerradius=0, marker_line_width=0)
    figure.update_layout(bargap=0.25)

    return polish_graph(figure, grid="y")

def create_pareto_graph(df, x_axis, y_axis_bar, y_axis_line, custom_col=None):
    t = CHART_THEME
    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=df[x_axis], y=df[y_axis_bar], name=y_axis_bar, yaxis="y1",
        marker=dict(color=CHART_COLORS[0], cornerradius=0, line=dict(width=0)),
    ))

    fig.add_trace(go.Scatter(
        x=df[x_axis], y=df[y_axis_line], name="Cumulative %",
        yaxis="y2", mode="lines+markers",
        line=dict(color=CHART_COLORS[2],
        width=3, shape="spline", smoothing=0.6),
        marker=dict(size=7, color=CHART_COLORS[2],
        line=dict(width=2, color=t["surface"])),
        customdata=df[[custom_col]].values if custom_col else None
    ))

    polish_graph(
        fig, grid="y", hovermode="x unified", bargap=0.3,
        margin=dict(t=56, l=56, r=56, b=36),
    )

    fig.update_layout(
        xaxis=dict(title=x_axis),
        yaxis=dict(title=y_axis_bar, rangemode="tozero"),
        yaxis2=dict(
            title="Cumulative %", overlaying="y", side="right",
            range=[0, 105], ticksuffix="%", showgrid=False,
            zeroline=False, showline=False, ticks="",
            tickfont=dict(size=11, color=t["muted"]),
            title_font_size=11,
        ),
    )

    return fig


def create_pie_graph(graph_df, value_col, name_col, title=None):
    t = CHART_THEME
    height = max(450, min(650, 350 + len(graph_df) * 12))

    figure = px.pie(
        graph_df,
        values=value_col,
        hole=0.50,
        title=title,
        names=name_col,
        color=name_col,
        color_discrete_map=COLOR_MAP,
        color_discrete_sequence=CHART_COLORS,
    )

    figure.update_traces(
        textposition="inside",
        textinfo="percent",
        textfont=dict(size=11, color="#FFFFFF"),
        marker=dict(line=dict(color=t["surface"], width=2)),
        hovertemplate="<b>%{label}</b><br>%{value:,} (%{percent})<extra></extra>",
    )

    if graph_df.empty:
        figure.add_annotation(
            text="No data for the selected filters",
            x=0.5, y=0.5, xref="paper", yref="paper",
            showarrow=False,
            font=dict(size=13, color=t["muted"]),
        )

    polish_graph(
        figure,
        grid=None,
        legend=dict(
            orientation="h", yanchor="top", y=-0.12,
            xanchor="center", x=0.5,
            font=dict(size=11),
            entrywidth=0.18,
            entrywidthmode="fraction",
        ),
        margin=dict(t=80, b=40, l=40, r=160),
    )

    figure.update_layout(
        height=height,
        title=dict(font=dict(size=17, color=t["text"]), x=0.02, xanchor="left"),
    )

    return figure


def scatter_graph(graph_df, x_axis, y_axis, size_value, hover_value=None, custom_data = None):
    figure = px.scatter(
        graph_df,
        x=x_axis, y=y_axis,
        size=size_value,
        hover_name=hover_value,
        size_max=40,
        color_discrete_sequence=CHART_COLORS,
        custom_data=custom_data,
    )

    figure.update_traces(
        marker=dict(
            opacity=0.7,
            line=dict(width=1, color=CHART_THEME["surface"]),
        )
    )

    return polish_graph(figure, grid="both")


def create_scatter_length_distribution_graph(
    graph_df, x_axis="video_length", y_axis="count"
):
    graph_df = graph_df.copy()
    thresholds = [0, 1, 2, 5, 10, 20, 30, 60, 100, 200, 300, 600, 1200]

    graph_df["video_length_log"] = np.log1p(graph_df[x_axis])
    graph_df["bubble_size"] = np.sqrt(graph_df[y_axis])

    figure = px.scatter(
        graph_df,
        x="video_length_log",
        y=y_axis,
        size="bubble_size",
        color_discrete_sequence=CHART_COLORS,
    )

    upper_bound = graph_df[x_axis].max() if not graph_df.empty else 0
    tick_mins = [m for m in thresholds if m <= upper_bound * 1.1]

    figure.update_traces(
        marker=dict(
            opacity=0.7,
            line=dict(width=1, color=CHART_THEME["surface"]),
        ),
        customdata=np.column_stack([graph_df[x_axis], graph_df[y_axis]]),
        hovertemplate=(
            "<b>Video Length:</b> %{customdata[0]:.1f} min<br>"
            "<b>Count:</b> %{customdata[1]:,}<extra></extra>"
        ),
    )

    polish_graph(figure, grid="both")
    figure.update_xaxes(
        tickmode="array",
        tickvals=np.log1p(tick_mins),
        ticktext=[f"{m} m" for m in tick_mins],
        title_text="Video Length in mins",
    )

    return figure


def create_dot_graph(df, label, series, names=None, sort_by=None, log=False):
    t = CHART_THEME
    names = names or series
    d = df.sort_values(sort_by or series[0])
    fig = go.Figure()

    if len(series) > 1:
        lows, highs = d[series].min(axis=1), d[series].max(axis=1)
        xs, ys = [], []

        for lbl, lo, hi in zip(d[label], lows, highs):
            xs.extend([lo, hi, None])
            ys.extend([lbl, lbl, None])

        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="lines",
            hoverinfo="skip", showlegend=False,
            line=dict(width=3),
        ))

    for col, name, color in zip(series, names, CHART_COLORS):
        fig.add_trace(go.Scatter(
            x=d[col], y=d[label], mode="markers", name=name,
            marker=dict(size=12, color=color,
                        line=dict(width=2, color=t["surface"])),
        ))

    polish_graph(fig, grid="y")
    fig.update_yaxes(
        categoryorder="array",
        categoryarray=list(d[label]),
        griddash="dot",
    )
    fig.update_xaxes(type="log" if log else "linear")

    return fig
