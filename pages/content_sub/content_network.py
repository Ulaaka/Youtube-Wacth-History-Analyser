import networkx as nx
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc
from utils.helpers import  create_id_name
from queries.container import get_query
from queries.cache import user_cache
from visual.advanced_graphs import create_cluster_graph
from visual.inputs import create_dropdown, create_filter_panel
from visual.components import create_card
from dash import (
    html,
    dcc,
    callback,
    Output,
    Input,
    clientside_callback
)


PAGE_NAME = "content_network"
name_dict = create_id_name(page_name=PAGE_NAME)

GRAPH_ID = name_dict["graph"]
CLUSTER_DROPDOWN_ID = name_dict["dropdown"] + "_content_clusters"
TYPE_ID = f"{PAGE_NAME}_type"

SHOW_VIDEO = 2
MAX_TITLE = 25

def content_network_layout():
    _, comms, _, _, _ = get_network(None)

    if not comms:
        return dmc.Text("Data is too small to find content patterns", c="dimmed", ta="center", mt="lg")

    options = get_cluster_options(None)

    type_dropdown = create_dropdown(
        id=TYPE_ID,
        text="Video Type",
        options= ["All", "Video", "Reel", "Unavailable"],
        value="All",
        size=4
    )

    cluster_dropdown = create_dropdown(
        id=CLUSTER_DROPDOWN_ID,
        text="Select Cluster:",
        options=options,
        value=options[0]["value"],
        size=6
    )

    card = create_card(name="Discover your pattern. Which videos are often followed by others")
    filter_panel = create_filter_panel(row_list=[dbc.Row([type_dropdown, cluster_dropdown])])

    return html.Div([
        card,
        html.Br(),
        filter_panel,
        html.Br(),
        dcc.Graph(id=GRAPH_ID)
    ])


@user_cache
def get_network(video_type):
    score_board = get_query().videos.content_network(video_type=video_type)

    labels = {}
    urls = {}

    for pair in score_board:
        for name, url in pair:
            if (name, url) in labels:
                continue
            label, i = str(name), 2
            while label in urls:
                label, i = f"{name} ({i})", i + 1
            labels[(name, url)] = label
            urls[label] = url

    G = nx.Graph()
    for (a, b), w in score_board.items():
        a, b = labels[a], labels[b]
        if G.has_edge(a, b):
            G[a][b]["weight"] += w
        else:
            G.add_edge(a, b, weight=w)

    comms = nx.community.louvain_communities(G, weight="weight", seed=42)
    comms.sort(key=len, reverse=True)

    strength = dict(G.degree(weight="weight"))
    max_s = max(strength.values(), default=1) or 1
    return G, comms, strength, max_s, urls

def get_cluster_options(video_type):
    _, comms, strength, _, _ = get_network(video_type)

    options = []
    for index, comm in enumerate(comms):
        ranked = sorted(comm, key=lambda n: strength[n], reverse=True)[:SHOW_VIDEO]
        label = f"Cluster {index + 1} · {len(comm)} nodes · {', '.join((n[:MAX_TITLE] +  "…") for n in ranked)}"
        options.append({"label": label, "value": index, "title": "\n".join(ranked)})

    return options


@user_cache
def get_positions(ci, video_type):
    G, comms, _, _, _ = get_network(video_type)
    return nx.spring_layout(G.subgraph(comms[ci]), weight="weight", seed=42)


@user_cache
def build_content_cluster(chosen_cluster, video_type):
    G, comms, strength, max_s, urls = get_network(video_type)

    if chosen_cluster is None or chosen_cluster < 0 or chosen_cluster >= len(comms):
        return go.Figure()

    pos = get_positions(chosen_cluster, video_type)

    figure = create_cluster_graph(
        G,
        comms[chosen_cluster],
        chosen_cluster,
        strength,
        max_s,
        pos=pos,
    )

    url_at = {
        (round(float(x), 9), round(float(y), 9)): urls[node]
        for node, (x, y) in pos.items()
    }

    for trace in figure.data:
        if "markers" in (trace.mode or ""):
            trace.customdata = [
                None if x is None else url_at.get((round(float(x), 9), round(float(y), 9)))
                for x, y in zip(trace.x, trace.y)
            ]

    return figure


@callback(
    Output(CLUSTER_DROPDOWN_ID, "options"),
    Output(CLUSTER_DROPDOWN_ID, "value"),
    Input(TYPE_ID, "value"),
    prevent_initial_call=True
)
def update_cluster_options(video_type):
    video_type = None if video_type == "All" else video_type.lower()
    options = get_cluster_options(video_type)

    return options, options[0]["value"] if options else None

@callback(
    Output(GRAPH_ID, "figure"),
    Input(CLUSTER_DROPDOWN_ID, "value"),
    Input(TYPE_ID, "value"),
)
def update_content_cluster(chosen_cluster, video_type):
    video_type = None if video_type == "All" else video_type.lower()

    return build_content_cluster(chosen_cluster, video_type)


clientside_callback(
    """
    function(clickData) {
        const url = clickData?.points?.[0]?.customdata;
        if (url) {
            window.open(url, "_blank", "noopener");
        }
        return null;
    }
    """,
    Output(GRAPH_ID, "clickData"),
    Input(GRAPH_ID, "clickData"),
    prevent_initial_call=True
)