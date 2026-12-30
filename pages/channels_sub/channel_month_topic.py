import dash_bootstrap_components as dbc
import dash_mantine_components as dmc
from dash import Input, Output, State, callback, dcc, html
from utils.helpers import create_id_name
from queries.container import get_query
from queries.cache import user_cache
from visual.inputs import create_button, create_dropdown, create_filter_details
from visual.components import create_card, create_table, create_timeline_channel, create_accordion, create_scroll_area
from main.html_parser import category_mapping


PAGE_NAME = "channel_month"
name_dict = create_id_name(page_name=PAGE_NAME)

SCROLL_ID = name_dict["scroll"]
ACCORDION_ID = name_dict["accordion"]
DOWNLOAD_ID = name_dict["download"]
DOWNLOAD_BUTTON_ID = name_dict["download_button"]

TYPE_DROPDOWN_ID = f'{name_dict["dropdown"]}_type'
CATEGORY_DROPDOWN_ID = f'{name_dict["dropdown"]}_category'


def channel_month_layout():
    category_dropdown = create_dropdown(
        id=CATEGORY_DROPDOWN_ID,
        text="Category",
        options=["All"] + list(category_mapping.values()),
        value="All"
    )

    type_dropdown = create_dropdown(
        id=TYPE_DROPDOWN_ID,
        text="Video Type",
        options=["All", "Video", "Reel", "Unavailable"],
        value="All"
    )

    download_button = create_button(id=DOWNLOAD_BUTTON_ID)
    accordion = create_accordion(id=ACCORDION_ID)
    scroll_area = create_scroll_area(id=SCROLL_ID)
    card_page = create_card(name="Most Watched Channels For Each Month")
    details = create_filter_details(
        row_list=[
            dbc.Row(
                [
                    category_dropdown,
                    type_dropdown
                ]
            )
        ]
    )

    return dmc.MantineProvider(
        html.Div([
            card_page,
            html.Br(),
            details,
            html.Br(),
            scroll_area,
            html.Br(),
            download_button,
            accordion,
            dcc.Download(id=DOWNLOAD_ID)
        ])
    )


@user_cache
def channel_month_result(video_category, video_type):
    return get_query().channels.most_watched_channel_per_month(
        video_category=video_category,
        video_type=video_type
    )


@user_cache
def build_channel_month(video_category, video_type):
    df = channel_month_result(video_category, video_type)

    if df.empty:
        return html.Div("No data for these filters"), []

    scroll = create_timeline_channel(
        df,
        "Channel Name",
        "Channel URL",
        "Category",
        "Total Watch",
        "Year - Month"
    )

    accordion = \
    [
        dbc.AccordionItem(
            create_table(df, url="Channel URL"),
            title="Show data"
        )
    ]

    return scroll, accordion


@callback(
    Output(SCROLL_ID, "children"),
    Output(ACCORDION_ID, "children"),
    Input(CATEGORY_DROPDOWN_ID, "value"),
    Input(TYPE_DROPDOWN_ID, "value")
)
def update_table(video_category, video_type):
    video_category = None if video_category == "All" else video_category
    video_type = None if video_type == "All" else video_type.lower()

    return build_channel_month(video_category, video_type)


@callback(
    Output(DOWNLOAD_ID, "data"),
    Input(DOWNLOAD_BUTTON_ID, "n_clicks"),
    State(CATEGORY_DROPDOWN_ID, "value"),
    State(TYPE_DROPDOWN_ID, "value"),
    prevent_initial_call=True
)
def download_channel_month_csv(_, video_category, video_type):
    video_category = None if video_category == "All" else video_category
    video_type = None if video_type == "All" else video_type.lower()
    df = channel_month_result(video_category, video_type)

    return dcc.send_data_frame(
        df.to_csv,
        f"channel_month.csv",
        index=False
    )