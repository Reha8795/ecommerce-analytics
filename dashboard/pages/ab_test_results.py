from __future__ import annotations

import dash_bootstrap_components as dbc
import plotly.express as px
from dash import dcc, html, register_page

from data_access import simulate_ab_test


register_page(__name__, path="/ab-test-results", name="A/B Test Results", order=2)


def layout():
    results, error = simulate_ab_test()
    summary = results["summary"]

    alerts = []
    if error:
        alerts.append(
            dbc.Alert(
                f"Database connection warning: {error}",
                color="warning",
                class_name="page-alert",
            )
        )

    figure = px.bar(
        summary,
        x="group",
        y="conversion_rate",
        error_y="ci_half_width",
        color="group",
        title="Simulated Conversion Rate by Experiment Group",
        text_auto=".1%",
        color_discrete_map={"control": "#5c7c8a", "treatment": "#cb6a36"},
    )
    figure.update_traces(textposition="outside")
    figure.update_layout(
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.68)",
        margin=dict(l=20, r=20, t=60, b=20),
        yaxis_tickformat=".0%",
    )

    ci_low, ci_high = results["confidence_interval"]

    summary_card = dbc.Card(
        dbc.CardBody(
            [
                html.Div("Experiment Summary", className="metric-label"),
                html.H3(f"p-value: {results['p_value']:.4f}", className="summary-stat"),
                html.P(
                    f"95% CI for lift: {ci_low:.2%} to {ci_high:.2%}",
                    className="summary-copy",
                ),
                html.P(
                    f"Cohen's h: {results['cohens_h']:.4f}",
                    className="summary-copy",
                ),
                html.P(results["assumption"], className="summary-copy muted-copy"),
                html.P(results["recommendation"], className="summary-copy recommendation-copy"),
            ]
        ),
        class_name="metric-card metric-ink",
    )

    return html.Div(
        [
            html.H2("A/B Test Results", className="page-title"),
            html.P(
                "A simulated checkout experiment assigns half of customers to a treatment group and applies a 3-point conversion lift to estimate impact.",
                className="page-subtitle",
            ),
            *alerts,
            dbc.Row(
                [
                    dbc.Col(
                        dbc.Card(
                            dbc.CardBody(
                                dcc.Graph(figure=figure, config={"displayModeBar": False})
                            ),
                            class_name="chart-card",
                        ),
                        lg=7,
                    ),
                    dbc.Col(summary_card, lg=5),
                ],
                class_name="g-4",
            ),
        ]
    )

