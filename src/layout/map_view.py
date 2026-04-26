from typing import Dict

import dash_leaflet as dl
from dash import html

from state import GliderState

# Distinct colours for up to 10 glider tracks
_TRACK_COLOURS = [
    "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
    "#42d4f4", "#f032e6", "#bfef45", "#fabed4", "#469990",
]


def build_map() -> dl.Map:
    return dl.Map(
        id="map",
        center=[58.0, 2.0],
        zoom=7,
        style={"height": "72vh"},
        children=[
            dl.LayersControl([
                dl.BaseLayer(
                    dl.TileLayer(
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
                        attribution="© OpenStreetMap contributors",
                        maxZoom=19,
                    ),
                    name="OpenStreetMap",
                    checked=True,
                ),
                dl.Overlay(
                    dl.LayerGroup(id="glider-tracks"),
                    name="Tracks",
                    checked=True,
                ),
                dl.Overlay(
                    dl.LayerGroup(id="glider-markers"),
                    name="Gliders",
                    checked=True,
                ),
            ]),
        ],
    )


def build_markers(gliders: Dict[str, GliderState]) -> list:
    markers = []
    for g in gliders.values():
        if g.lat == 0.0 and g.lon == 0.0:
            continue
        markers.append(
            dl.Marker(
                position=[g.lat, g.lon],
                children=[
                    dl.Tooltip(g.name),
                    dl.Popup(
                        html.Div([
                            html.B(g.name),
                            html.Br(),
                            html.Span(f"Lat: {g.lat:.4f}°  Lon: {g.lon:.4f}°"),
                        ])
                    ),
                ],
            )
        )
    return markers


def build_tracks(gliders: Dict[str, GliderState]) -> list:
    polylines = []
    for i, g in enumerate(gliders.values()):
        if len(g.track) < 2:
            continue
        polylines.append(
            dl.Polyline(
                positions=[[lat, lon] for lat, lon in g.track],
                color=_TRACK_COLOURS[i % len(_TRACK_COLOURS)],
                weight=2,
                opacity=0.75,
                children=[dl.Tooltip(f"{g.name} track")],
            )
        )
    return polylines
