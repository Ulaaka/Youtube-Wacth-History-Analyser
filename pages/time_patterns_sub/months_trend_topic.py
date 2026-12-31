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
    create_dropdown,
    create_filter_details,
    create_month_picker,
    create_number_input,
    create_radio_group
)
from visual.theme import style_graph



PAGE_NAME = "months_trend"
name_dict = create_id_name(page_name=PAGE_NAME)

ACCORDION_ID = name_dict["accordion"]
DOWNLOAD_ID = name_dict["download"]
DOWNLOAD_BUTTON_ID = name_dict["download_button"]

PRESET_ID = f"{PAGE_NAME}_preset"
CUSTOM_MONTHS_ID = f"{PAGE_NAME}_custom_months"
CUSTOM_WRAP_ID = f"{PAGE_NAME}_custom_wrap"
SHOW_BY_ID = f"{PAGE_NAME}_show_by"
START_MONTH_ID = f"{PAGE_NAME}_start_month"
MAIN_GRAPH_ID = f"{PAGE_NAME}_graph_main"
BUMP_GRAPH_ID = f"{PAGE_NAME}_graph_bump"
COMPOSITION_GRAPH_ID = f"{PAGE_NAME}_graph_composition"
RANKING_GRAPH_ID = f"{PAGE_NAME}_graph_ranking"

BUMP_TITLE_ID = f"{PAGE_NAME}_bump_title"
COMPOSITION_TITLE_ID = f"{PAGE_NAME}_composition_title"

ROW_ID = f"{PAGE_NAME}_row"


def handle_limits(preset, custom_months, start_month=None):
    count = custom_months if preset == "custom" else preset
    count = max(1, min(12, int(count or 6)))

    months = get_query().trends.available_months()
    chosen_month = (start_month or "")[:7]
    lower = next((i for i, month in enumerate(months, 1) if month <= chosen_month), 1)
    return lower, lower + count - 1


def create_presets_month(input_list):
    custom = [{"label": "Custom", "value": "custom"}]
    result = [{"label": f"{num} months", "value": str(num)} for num in input_list]
    return result + custom


def format_month_range(months):
    return f"{months.min()} to {months.max()}"


def months_trend_layout():
    card_page = create_card("Watch Activity For Each Selected Month")

    preset_filter = \
    create_radio_group(
        id=PRESET_ID,
        data=create_presets_month([3, 6, 9, 12]),
        default_value="6"
    )

    show_by_dropdown = create_dropdown(
        id=SHOW_BY_ID,
        text="Show By",
        options=["Category", "Video Type"],
        value="Category",
        size=4,
        as_row=False
    )

    start_month_picker = create_month_picker(
        id=START_MONTH_ID,
        name="Look back from",
        months=get_query().trends.available_months(),
        size=4
    )

    custom_number_col = html.Div(
        create_number_input(
            id=CUSTOM_MONTHS_ID,
            name="Months to show (1 to 12)",
            value=6,
            size=12
        ),
        id=CUSTOM_WRAP_ID,
        className="col-md-4",
        style={"display": "none"}
    )
    row = create_row([start_month_picker, show_by_dropdown, custom_number_col])
    download_button = create_button(id=DOWNLOAD_BUTTON_ID)
    accordion = create_accordion(id=ACCORDION_ID)
    details = create_filter_details(row_list=[preset_filter, row])

    graphs = \
        [
            create_wrapping_card("Busiest months", MAIN_GRAPH_ID, 12),
            create_wrapping_card("Rank changes by month", BUMP_GRAPH_ID, 12, title_id=BUMP_TITLE_ID),
            create_wrapping_card("By category", COMPOSITION_GRAPH_ID, 7, title_id=COMPOSITION_TITLE_ID),
            create_wrapping_card("Ranked by month", RANKING_GRAPH_ID, 5)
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
def months_trend_result(lower, upper, chosen):
    return get_query().trends.monthly_trend_updated(
        category_or_type=chosen,
        lower_limit=lower,
        upper_limit = upper
    )


@user_cache
def build_months_trend(lower, upper, chosen):
    main_df, composition_df, ranking_df, df_total, df_avg, highlight = months_trend_result(lower, upper, chosen)
    main_df = main_df.copy()

    figure_main = style_graph(create_stacked_bar_graph(
        main_df,
        chosen,
        x_axis="Month",
        y_axis="Sub Count",
        hover="Total Count"
        ), height=380
    )

    figure_bump = style_graph(
        create_bump_graph(
            main_df,
            "Month",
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
            "Month"
        ), height=340
    )

    stats = \
    [
        create_block(label="Date Range", value=format_month_range(main_df["Month"]), size=4),
        create_block(label="Total Number of Videos", value=df_total, size=4),
        create_block(label="Average Number of Videos Per Month", value=df_avg, size=4)
    ]

    accordion = \
    [
        dbc.AccordionItem(
            create_table(table_df=main_df),
            title="Show Table"
        )
    ]

    return (figure_main, figure_bump, figure_composition, figure_ranking, accordion, stats,
            f"{chosen} rank changes by month", f"By {chosen.lower()}")


@callback(
    Output(CUSTOM_WRAP_ID, "style"),
    Input(PRESET_ID, "value")
)
def toggle_custom_months(preset):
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
    Input(CUSTOM_MONTHS_ID, "value"),
    Input(SHOW_BY_ID, "value"),
    Input(START_MONTH_ID, "value")
)
def update_graph(preset, custom_months, chosen, start_month):
    lower, upper = handle_limits(preset, custom_months, start_month)
    return build_months_trend(lower, upper, chosen)


@callback(
    Output(DOWNLOAD_ID, "data"),
    Input(DOWNLOAD_BUTTON_ID, "n_clicks"),
    State(PRESET_ID, "value"),
    State(CUSTOM_MONTHS_ID, "value"),
    State(SHOW_BY_ID, "value"),
    State(START_MONTH_ID, "value"),
    prevent_initial_call=True
)
def download_month_trend_csv(_, preset, custom_months, chosen, start_month):
    lower, upper = handle_limits(preset, custom_months, start_month)
    result= months_trend_result(lower, upper, chosen)

    return dcc.send_data_frame(
        result[0].to_csv,
        f"month_trend_months.csv",
        index=False
    )