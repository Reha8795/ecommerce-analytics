from __future__ import annotations

from pathlib import Path

import dash
import dash_bootstrap_components as dbc
from dash import Dash, html


BASE_DIR = Path(__file__).resolve().parent

app = Dash(
    __name__,
    use_pages=True,
    pages_folder=str(BASE_DIR / "pages"),
    assets_folder=str(BASE_DIR / "assets"),
    external_stylesheets=[dbc.themes.SANDSTONE],
    suppress_callback_exceptions=True,
    title="E-Commerce Analytics",
)
server = app.server


def build_navigation() -> dbc.Nav:
    nav_links = [
        dbc.NavLink(
            page["name"],
            href=page["relative_path"],
            active="exact",
            class_name="nav-pill",
        )
        for page in sorted(dash.page_registry.values(), key=lambda item: item.get("order", 999))
    ]
    return dbc.Nav(nav_links, pills=True, class_name="nav-pills-shell")


app.layout = dbc.Container(
    [
        dbc.Row(
            [
                dbc.Col(
                    [
                        html.Div("Mercado Pulse", className="brand-wordmark"),
                        html.H1(
                            "A full-stack analytics cockpit for Olist commerce performance",
                            className="hero-title",
                        ),
                        html.P(
                            "Track marketplace revenue, customer quality, and experiment outcomes from a single PostgreSQL-backed Dash app.",
                            className="hero-subtitle",
                        ),
                    ],
                    lg=8,
                ),
                dbc.Col(build_navigation(), lg=4, class_name="nav-column"),
            ],
            class_name="hero-row",
        ),
        html.Div(dash.page_container, className="page-shell"),
    ],
    fluid=True,
    class_name="app-shell",
)


if __name__ == "__main__":
    app.run(debug=True)

