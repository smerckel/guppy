from datetime import datetime
from typing import Dict, List

import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from dash import dcc, html
from plotly.subplots import make_subplots

import glider_config as cfg_loader
from glider_config import GliderConfig, Parameter
from state import GliderState
from utils.logging import get_logger

logger = get_logger(__name__)

_COLORS = [
    "#2196F3", "#FF9800", "#4CAF50", "#F44336", "#9C27B0",
    "#00BCD4", "#FF5722", "#607D8B", "#8BC34A", "#E91E63",
]

# Parameters whose y-axis should be inverted (deeper = further down)
_INVERT_AXIS_KEYWORDS = ("depth", "pressure", "dbar")


def _timestamps_to_dt(timestamps):
    return [datetime.fromtimestamp(t) for t in timestamps]


def _subplot_title(key: str, lookup: Dict[str, Parameter]) -> str:
    param = lookup.get(key)
    return f"{param.name} ({param.unit})" if param else key


def _build_figure(
    g: GliderState,
    keys: List[str],
    lookup: Dict[str, Parameter],
) -> go.Figure:
    times = _timestamps_to_dt(g.timestamps)
    all_data = {**g.engineering, **g.science}

    active = [k for k in keys if all_data.get(k)]
    if not active:
        fig = go.Figure()
        fig.add_annotation(text="No data yet", showarrow=False, font=dict(size=14, color="#aaa"))
        fig.update_layout(template="plotly_white", height=200)
        return fig

    fig = make_subplots(
        rows=len(active),
        cols=1,
        shared_xaxes=True,
        subplot_titles=[_subplot_title(k, lookup) for k in active],
        vertical_spacing=max(0.04, 0.30 / len(active)),
    )

    for row, (key, color) in enumerate(zip(active, _COLORS), start=1):
        vals = all_data.get(key, [])
        n = min(len(times), len(vals))
        fig.add_trace(
            go.Scatter(
                x=times[:n],
                y=vals[:n],
                mode="lines",
                line=dict(color=color, width=1.5),
                showlegend=False,
            ),
            row=row,
            col=1,
        )
        if any(kw in key for kw in _INVERT_AXIS_KEYWORDS):
            fig.update_yaxes(autorange="reversed", row=row, col=1)

    fig.update_layout(
        height=max(300, 160 * len(active)),
        margin=dict(l=55, r=20, t=40, b=30),
        template="plotly_white",
    )
    return fig


def build_glider_tabs(gliders: Dict[str, GliderState]) -> list:
    if not gliders:
        return [
            dbc.Tab(
                label="No gliders",
                tab_id="no-gliders",
                children=dbc.Alert("No gliders connected yet.", color="info", className="mt-3"),
            )
        ]

    tabs = []
    for g in gliders.values():
        config: GliderConfig | None = cfg_loader.load(g.glider_id)

        if config is None:
            logger.warning("No config found for glider %s, falling back to raw keys", g.glider_id)
            eng_keys = list(g.engineering.keys())
            sci_keys = list(g.science.keys())
            lookup: Dict[str, Parameter] = {}
            tab_label = g.name
        else:
            eng_keys = config.engineering
            sci_keys = config.science
            lookup = config.param_lookup()
            tab_label = config.name

        content = dbc.Row([
            dbc.Col([
                html.H6("Engineering", className="mt-3 text-muted"),
                dcc.Graph(
                    figure=_build_figure(g, eng_keys, lookup),
                    config={"displayModeBar": True, "scrollZoom": True},
                ),
            ], md=6),
            dbc.Col([
                html.H6("Science", className="mt-3 text-muted"),
                dcc.Graph(
                    figure=_build_figure(g, sci_keys, lookup),
                    config={"displayModeBar": True, "scrollZoom": True},
                ),
            ], md=6),
        ])
        tabs.append(dbc.Tab(label=tab_label, tab_id=g.glider_id, children=content))

    return tabs
