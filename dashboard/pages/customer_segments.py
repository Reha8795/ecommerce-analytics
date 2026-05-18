from __future__ import annotations

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from dash import Input, Output, callback, dcc, html, register_page

from data_access import load_rfm_data, load_state_options


register_page(__name__, path="/customer-segments", name="Customer Segments", order=1)


def empty_segment_figure():
    figure = px.scatter(
        pd.DataFrame({"recency_days": [], "frequency": []}),
        x="recency_days",
        y="frequency",
        title="RFM Segment Landscape",
    )
    figure.add_annotation(
        text="Load the warehouse to populate customer segment data.",
        showarrow=False,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        font={"size": 16},
    )
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.68)",
        margin=dict(l=20, r=20, t=60, b=20),
    )
    return figure


def build_figure(state: str):
    dataframe, _ = load_rfm_data(state)
    if dataframe.empty:
        return empty_segment_figure()

    figure = px.scatter(
        dataframe,
        x="recency_days",
        y="frequency",
        size="monetary",
        color="monetary_tier",
        hover_data=["customer_unique_id", "customer_state", "segment"],
        title="RFM Segment Landscape",
        color_discrete_map={
            "Low": "#8ca6b3",
            "Mid": "#4e8c8a",
            "High": "#d77a3d",
            "VIP": "#8d3f2b",
        },
    )
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.68)",
        margin=dict(l=20, r=20, t=60, b=20),
        legend_title_text="Monetary Tier",
    )
    figure.update_xaxes(title="Recency (days since most recent purchase)")
    figure.update_yaxes(title="Frequency (completed orders)")
    return figure


def layout():
    state_options, error = load_state_options()
    header = [
        html.H2("Customer Segments", className="page-title"),
        html.P(
            "Explore customer quality by recency, frequency, and monetary value, then narrow the view to a specific state.",
            className="page-subtitle",
        ),
    ]

    controls = dbc.Card(
        dbc.CardBody(
            [
                html.Div("State Filter", className="filter-label"),
                dcc.Dropdown(
                    id="state-filter",
                    options=state_options,
                    value="ALL",
                    clearable=False,
                    className="state-dropdown",
                ),
            ]
        ),
        class_name="filter-card",
    )

    body = [
        dbc.Row([dbc.Col(controls, lg=4)], class_name="g-4"),
        dbc.Row(
            [
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody(
                            dcc.Graph(
                                id="rfm-scatter",
                                figure=build_figure("ALL"),
                                config={"displayModeBar": False},
                            )
                        ),
                        class_name="chart-card section-gap",
                    )
                )
            ]
        ),
    ]

    if error:
        body.insert(
            0,
            dbc.Alert(
                f"Database connection warning: {error}",
                color="warning",
                class_name="page-alert",
            ),
        )

    return html.Div(header + body)


@callback(Output("rfm-scatter", "figure"), Input("state-filter", "value"))
def update_rfm_chart(selected_state: str):
    return build_figure(selected_state)
