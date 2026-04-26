import asyncio

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, callback, dcc
from asgiref.wsgi import WsgiToAsgi
from hypercorn.asyncio import serve
from hypercorn.config import Config

from data.stub import simulate
from layout.glider_tab import build_glider_tabs
from layout.map_view import build_map, build_markers, build_tracks
from state import get_all

from utils import logging

logger_manager = logging.LoggerManager()
logger_manager.set_level("debug")

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
)
app.title = "Guppy — Glider Operations"

app.layout = dbc.Container(
    fluid=True,
    className="px-3",
    children=[
        dcc.Interval(id="interval", interval=3000, n_intervals=0),
        dbc.NavbarSimple(
            brand="Guppy",
            brand_style={"fontSize": "1.4rem", "fontWeight": "bold"},
            color="dark",
            dark=True,
            className="mb-3 mx-n3",
        ),
        dbc.Tabs(
            active_tab="map",
            children=[
                dbc.Tab(
                    label="Map",
                    tab_id="map",
                    children=build_map(),
                ),
                dbc.Tab(
                    label="Gliders",
                    tab_id="gliders",
                    children=dbc.Tabs(id="glider-tabs", active_tab=None),
                ),
            ],
        ),
    ],
)


@callback(
    Output("glider-markers", "children"),
    Output("glider-tracks", "children"),
    Input("interval", "n_intervals"),
)
def update_map(n):
    gliders = get_all()
    return build_markers(gliders), build_tracks(gliders)


@callback(
    Output("glider-tabs", "children"),
    Input("interval", "n_intervals"),
)
def update_glider_tabs(n):
    return build_glider_tabs(get_all())


async def main(host: str = "0.0.0.0", port: int = 8050) -> None:
    asyncio.create_task(simulate())
    config = Config()
    config.bind = [f"{host}:{port}"]
    await serve(WsgiToAsgi(app.server), config)


if __name__ == "__main__":
    asyncio.run(main())
