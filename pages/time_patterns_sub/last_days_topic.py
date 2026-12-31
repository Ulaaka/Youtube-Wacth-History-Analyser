from datetime import date

import dash_bootstrap_components as dbc

from dash import Input, Output, State, callback, dcc, html

from utils.helpers import create_id_name
from queries.container import get_query
from queries.cache import user_cache

from visual.advanced_graphs import create_bump_graph
from visual.basic_graphs import (
    create_horizontal_bar_graph,
    create_pie_graph,
    create_stacked_bar_graph
)
from visual.components import (
    create_accordion,
    create_block,
    create_card,
    create_table,
    create_wrapping_card,
    create_row
)
from visual.inputs import (
    create_button,
    create_date_picker,
    create_dropdown,
    create_filter_details,
    create_number_input,
    create_radio_group
)
from visual.theme import style_graph



PAGE_NAME = "last_days"
name_dict = create_id_name(page_name=PAGE_NAME)

ACCORDION_ID = name_dict["accordion"]
DOWNLOAD_ID = name_dict["download"]
DOWNLOAD_BUTTON_ID = name_dict["download_button"]

PRESET_ID = f"{PAGE_NAME}_preset"
CUSTOM_DAYS_ID = f"{PAGE_NAME}_custom_days"
CUSTOM_WRAP_ID = f"{PAGE_NAME}_custom_wrap"
SHOW_BY_ID = f"{PAGE_NAME}_show_by"
START_DATE_ID = f"{PAGE_NAME}_start_date"
MAIN_GRAPH_ID = f"{PAGE_NAME}_graph_main"
BUMP_GRAPH_ID = f"{PAGE_NAME}_graph_bump"
COMPOSITION_GRAPH_ID = f"{PAGE_NAME}_graph_composition"
RANKING_GRAPH_ID = f"{PAGE_NAME}_graph_ranking"

BUMP_TITLE_ID = f"{PAGE_NAME}_bump_title"
COMPOSITION_TITLE_ID = f"{PAGE_NAME}_composition_title"

ROW_ID = f"{PAGE_NAME}_row"

def handle_limits(preset, custom_days, start_date=None):
    query = get_query()
    count = custom_days if preset == "custom" else preset
    count = max(1, min(30, int(count or 7)))
    first_day, last_day = query.trends.available_days()
    lower = 1
    if start_date and last_day:
        chosen = date.fromisoformat(start_date[:10])
        if first_day <= chosen <= last_day:
            lower = (last_day - chosen).days + 1
    return lower, lower + count - 1


def create_presets_day(input_list):
    custom = [{"label": "Custom", "value": "custom"}]
    result = [{"label": f"{num} days", "value": str(num)} for num in input_list]
    return result + custom


def format_day_range(dates):
    return f"{str(dates.min())[:10]} to {str(dates.max())[:10]}"


def last_days_layout():
    card_page = create_card("Watch Activity For Selected Last Days")
    query = get_query()
    preset_filter = \
    create_radio_group(
        id=PRESET_ID,
        data=create_presets_day([7, 14, 21, 30]),
        default_value=7
    )

    show_by_dropdown = create_dropdown(
        id=SHOW_BY_ID,
        text="Show By",
        options=["Category", "Video Type"],
        value="Category",
        size=4,
        as_row=False
    )

    first_day, last_day = query.trends.available_days()
    start_date_picker = create_date_picker(
        id=START_DATE_ID,
        name="Look back from",
        first_day=str(first_day) if first_day else None,
        last_day=str(last_day) if last_day else None,
        size=4
    )

    custom_number_col = html.Div(
        create_number_input(
            id=CUSTOM_DAYS_ID,
            name="Days to show (1 to 30)",
            value=7,
            size=12
        ),
        id=CUSTOM_WRAP_ID,
        className="col-md-4",
        style={"display": "none"}
    )
    row = create_row([start_date_picker, show_by_dropdown, custom_number_col])
    download_button = create_button(id=DOWNLOAD_BUTTON_ID)
    accordion = create_accordion(id=ACCORDION_ID)
    details = create_filter_details(row_list=[preset_filter, row])

    graphs = \
        [
            create_wrapping_card("Busiest days", MAIN_GRAPH_ID, 12),
            create_wrapping_card("Rank changes by day", BUMP_GRAPH_ID, 12, title_id=BUMP_TITLE_ID),
            create_wrapping_card("By category", COMPOSITION_GRAPH_ID, 7, title_id=COMPOSITION_TITLE_ID),
            create_wrapping_card("Ranked by day", RANKING_GRAPH_ID, 5)
        ]

    return html.Div([
        card_page,
        html.Br(),
        details,
        html.Br(),
        dbc.Row(id=ROW_ID, className="mb-3 g-3"),
        dbc.Row(graphs, className="g-3 mb-4"),
        html.Br(),
        download_button,
        accordion,
        dcc.Download(id=DOWNLOAD_ID)
    ])


@user_cache
def last_days_result(lower, upper, chosen):
    return get_query().trends.last_days_trend(
        category_or_type=chosen,
        lower_limit=lower,
        upper_limit = upper
    )


@user_cache
def build_last_days(lower, upper, chosen):
    main_df, composition_df, ranking_df, df_total, df_avg, highlight= last_days_result(lower, upper, chosen)
    main_df = main_df.copy()
    date_range = format_day_range(main_df["Date"]) if len(main_df) else "No videos in these days"

    figure_main = style_graph(create_stacked_bar_graph(
        main_df,
        chosen,
        x_axis="Date",
        y_axis="Sub Count",
        hover=["Total Count", "Day of Week"]
        ), height=380
    )

    figure_bump = style_graph(
        create_bump_graph(
            main_df,
            "Date",
            chosen,
            "Rank",
            highlight=highlight
        ), height=max(340, 30 * main_df[chosen].nunique())
    )

    figure_composition = style_graph(
        create_pie_graph(
            composition_df,
            "Total Count",
            chosen
        ), height=340
    )

    figure_ranking = style_graph(
        create_horizontal_bar_graph(
            ranking_df,
            "Total Count",
            "Date"
        ), height=max(340, 22 * len(ranking_df))
    )

    stats = \
    [
        create_block(label="Date Range", value=date_range, size=4),
        create_block(label="Total Number of Videos", value=df_total, size=4),
        create_block(label="Average Number of Videos Per Day", value=df_avg, size=4)
    ]

    accordion = \
    [
        dbc.AccordionItem(
            create_table(table_df=main_df),
            title="Show Table"
        )
    ]

    return (figure_main, figure_bump, figure_composition, figure_ranking, accordion, stats,
            f"{chosen} rank changes by day", f"By {chosen.lower()}")


@callback(
    Output(CUSTOM_WRAP_ID, "style"),
    Input(PRESET_ID, "value")
)
def toggle_custom_days(preset):
    return {"display": "block" if preset == "custom" else "none"}


@callback(
    Output(MAIN_GRAPH_ID, "figure"),
    Output(BUMP_GRAPH_ID, "figure"),
    Output(COMPOSITION_GRAPH_ID, "figure"),
    Output(RANKING_GRAPH_ID, "figure"),
    Output(ACCORDION_ID, "children"),
    Output(ROW_ID, "children"),
    Output(BUMP_TITLE_ID, "children"),
    Output(COMPOSITION_TITLE_ID, "children"),
    Input(PRESET_ID, "value"),
    Input(CUSTOM_DAYS_ID, "value"),
    Input(SHOW_BY_ID, "value"),
    Input(START_DATE_ID, "value")
)
def update_graph(preset, custom_days, chosen, start_date):
    lower, upper = handle_limits(preset, custom_days, start_date)
    return build_last_days(lower, upper, chosen)


@callback(
    Output(DOWNLOAD_ID, "data"),
    Input(DOWNLOAD_BUTTON_ID, "n_clicks"),
    State(PRESET_ID, "value"),
    State(CUSTOM_DAYS_ID, "value"),
    State(SHOW_BY_ID, "value"),
    State(START_DATE_ID, "value"),
    prevent_initial_call=True
)
def download_last_days_csv(_, preset, custom_days, chosen, start_date):
    lower, upper = handle_limits(preset, custom_days, start_date)
    result = last_days_result(lower, upper, chosen)

    return dcc.send_data_frame(
        result[0].to_csv,
        f"last_days.csv",
        index=False
    )