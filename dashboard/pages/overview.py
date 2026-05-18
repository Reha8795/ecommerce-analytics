from __future__ import annotations

import dash_bootstrap_components as dbc
import plotly.express as px
from dash import dcc, html, register_page

from data_access import load_monthly_revenue, load_order_status_mix, load_overview_metrics


register_page(__name__, path="/", name="Overview", order=0)


def metric_card(title: str, value: str, accent: str) -> dbc.Card:
    return dbc.Card(
        dbc.CardBody(
            [
                html.Div(title, className="metric-label"),
                html.Div(value, className="metric-value"),
            ]
        ),
        class_name=f"metric-card metric-{accent}",
    )


def layout():
    metrics, metric_error = load_overview_metrics()
    monthly_revenue, revenue_error = load_monthly_revenue()
    status_mix, status_error = load_order_status_mix()

    content = []
    if metric_error:
        content.append(
            dbc.Alert(
                f"Database connection warning: {metric_error}",
                color="warning",
                class_name="page-alert",
            )
        )

    metric_row = dbc.Row(
        [
            dbc.Col(metric_card("Total Revenue", f"R$ {metrics['total_revenue']:,.2f}", "amber"), md=6, xl=3),
            dbc.Col(metric_card("Total Orders", f"{metrics['total_orders']:,}", "ink"), md=6, xl=3),
            dbc.Col(
                metric_card("Average Order Value", f"R$ {metrics['average_order_value']:,.2f}", "teal"),
                md=6,
                xl=3,
            ),
            dbc.Col(
                metric_card("Average Delivery Days", f"{metrics['average_delivery_days']:.2f}", "coral"),
                md=6,
                xl=3,
            ),
        ],
        class_name="g-4",
    )
    content.append(metric_row)

    if not monthly_revenue.empty:
        revenue_figure = px.area(
            monthly_revenue,
            x="order_month",
            y="revenue",
            markers=True,
            title="Monthly Revenue Trend",
            color_discrete_sequence=["#c96b3c"],
        )
        revenue_figure.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.65)",
            margin=dict(l=20, r=20, t=60, b=20),
        )
    else:
        revenue_figure = None

    if not status_mix.empty:
        status_figure = px.bar(
            status_mix,
            x="order_status",
            y="order_count",
            title="Order Status Distribution",
            color="order_status",
            color_discrete_sequence=px.colors.qualitative.Safe,
        )
        status_figure.update_layout(
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.65)",
            margin=dict(l=20, r=20, t=60, b=20),
        )
    else:
        status_figure = None

    chart_row = dbc.Row(
        [
            dbc.Col(
                dbc.Card(
                    dbc.CardBody(
                        dcc.Graph(
                            figure=revenue_figure,
                            config={"displayModeBar": False},
                        )
                        if revenue_figure
                        else dbc.Alert("Run dbt models to populate revenue data.", color="light")
                    ),
                    class_name="chart-card",
                ),
                lg=7,
            ),
            dbc.Col(
                dbc.Card(
                    dbc.CardBody(
                        dcc.Graph(
                            figure=status_figure,
                            config={"displayModeBar": False},
                        )
                        if status_figure
                        else dbc.Alert("Run dbt models to populate order status data.", color="light")
                    ),
                    class_name="chart-card",
                ),
                lg=5,
            ),
        ],
        class_name="g-4 section-gap",
    )
    content.append(chart_row)

    if revenue_error or status_error:
        content.append(
            html.P(
                "Some overview charts could not be rendered because the analytics schema is still empty or unavailable.",
                className="page-note",
            )
        )

    return html.Div(content)

