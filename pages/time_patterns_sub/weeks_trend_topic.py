from datetime import date, timedelta
from datetime import datetime
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html
from queries.cache import user_cache
from queries.container import get_query
from utils.helpers import create_id_name
from visual.advanced_graphs import create_bump_graph
from visual.basic_graphs import (
    create_pie_graph,
    create_stacked_bar_graph,
    create_horizontal_bar_graph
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

PAGE_NAME = "weeks_trend"
name_dict = create_id_name(page_name=PAGE_NAME)

ACCORDION_ID = name_dict["accordion"]
DOWNLOAD_ID = name_dict["download"]
DOWNLOAD_BUTTON_ID = name_dict["download_button"]

PRESET_ID = f"{PAGE_NAME}_preset"
CUSTOM_WEEKS_ID = f"{PAGE_NAME}_custom_weeks"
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

def handle_limits(preset, custom_weeks, start_date=None):
    count = custom_weeks if preset == "custom" else preset
    count = max(1, min(26, int(count or 7)))

    weeks = get_query().trends.available_weeks()
    chosen = (start_date or "")[:10]
    lower = next((i for i, monday in enumerate(weeks, 1) if monday <= chosen), 1)
    return lower, lower + count - 1

def create_presets_week(input_list):
    custom = [{"label": "Custom", "value": "custom"}]
    result = [{"label": f"{num} weeks", "value": str(num)} for num in input_list]
    return result + custom

def format_date_range(weeks):
    return f"{weeks.min()[:10]} to {weeks.max()[-10:]}"

def weeks_trend_layout():
    card_page = create_card("Watch Activity For Each Selected Week")

    preset_filter = \
    create_radio_group(
        id=PRESET_ID,
        data=create_presets_week([3, 7, 12, 26]),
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

    weeks = get_query().trends.available_weeks()
    first_day = weeks[-1] if weeks else None
    last_day = str(date.fromisoformat(weeks[0]) + timedelta(days=6)) if weeks else None
    start_date_picker = create_date_picker(
        id=START_DATE_ID,
        name="Look back from",
        first_day=first_day,
        last_day=last_day,
        size=4
    )

    custom_number_col = html.Div(
        create_number_input(
            id=CUSTOM_WEEKS_ID,
            name="Weeks to show (1 to 26)",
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

    graphs = [
        create_wrapping_card("Busiest weeks", MAIN_GRAPH_ID, 12),
        create_wrapping_card("Rank changes by week", BUMP_GRAPH_ID, 12, title_id=BUMP_TITLE_ID),
        create_wrapping_card("By category", COMPOSITION_GRAPH_ID, 7, title_id=COMPOSITION_TITLE_ID),
        create_wrapping_card("Ranked by week", RANKING_GRAPH_ID, 5)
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
def weeks_trend_result(lower_limit, upper_limit, chosen):
    return get_query().trends.weekly_trend_updated(
        category_or_type=chosen,
        lower_limit=lower_limit,
        upper_limit=upper_limit
    )


@user_cache
def build_weeks_trend(lower_limit, upper_limit, chosen):
    main_df, composition_df, ranking_df, df_total, df_avg, highlight = weeks_trend_result(
        lower_limit, upper_limit, chosen
    )

    figure_main = style_graph(
        create_stacked_bar_graph(
            main_df,
            chosen,
            x_axis="Week",
            y_axis="Sub Count",
            hover="Total Count"
        ),
        height=380
    )

    figure_bump = style_graph(
        create_bump_graph(
            main_df,
            "Week",
            chosen,
            "Rank",
            highlight=highlight
        ),
        height=max(340, 30 * main_df[chosen].nunique())
    )

    figure_composition = style_graph(
        create_pie_graph(
            composition_df,
            "Total Count",
            chosen
        ),
        height=340
    )

    figure_ranking = style_graph(
        create_horizontal_bar_graph(
            ranking_df,
            "Total Count",
            "Week"
        ), height=340
    )

    stats = [
        create_block(label="Date Range", value=format_date_range(main_df["Week"]), size=4),
        create_block(label="Total Number of Videos", value=df_total, size=4),
        create_block(label="Average Number of Videos Per Week", value=df_avg, size=4)
    ]

    accordion_items = [
        dbc.AccordionItem(
            create_table(table_df=main_df),
            title="Show Table"
        )
    ]

    return (
        figure_main,
        figure_bump,
        figure_composition,
        figure_ranking,
        accordion_items,
        stats,
        f"{chosen} rank changes by week",
        f"By {chosen.lower()}"
    )


@callback(
    Output(CUSTOM_WRAP_ID, "style"),
    Input(PRESET_ID, "value")
)
def toggle_custom_weeks(preset):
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
    Input(CUSTOM_WEEKS_ID, "value"),
    Input(SHOW_BY_ID, "value"),
    Input(START_DATE_ID, "value")
)
def update_graph(preset, custom_weeks, chosen, start_date):
    lower, upper = handle_limits(preset, custom_weeks, start_date)
    return build_weeks_trend(lower, upper, chosen)


@callback(
    Output(DOWNLOAD_ID, "data"),
    Input(DOWNLOAD_BUTTON_ID, "n_clicks"),
    State(PRESET_ID, "value"),
    State(CUSTOM_WEEKS_ID, "value"),
    State(SHOW_BY_ID, "value"),
    State(START_DATE_ID, "value"),
    prevent_initial_call=True
)
def download_week_trend_csv(_, preset, custom_weeks, chosen, start_date):
    lower, upper = handle_limits(preset, custom_weeks, start_date)
    result = weeks_trend_result(lower, upper, chosen)

    return dcc.send_data_frame(
        result[0].to_csv,
        "week_trend_weeks.csv",
        index=False
    )