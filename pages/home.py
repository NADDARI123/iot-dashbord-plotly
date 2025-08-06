from dash import html, dcc, Input, Output
import dash_bootstrap_components as dbc
from dash import callback, ctx

layout = html.Div([
    dcc.Store(id="lang-store"),  # pour garantir l'accès depuis layout
    html.Div(id="home-content")
])

@callback(
    Output("home-content", "children"),
    Input("lang-store", "data")
)
def render_home_content(lang):
    # Textes traduits
    t = {
        "title": "Welcome to the IoT Dashboard" if lang == "en" else "Bienvenue sur le tableau de bord IoT",
        "subtitle": "Use the sidebar to navigate between sections." if lang == "en" else "Utilisez la barre latérale pour naviguer entre les sections.",
        "clients": "Clients" if lang == "en" else "Clients",
        "devices": "Devices" if lang == "en" else "Appareils",
        "gateways": "Gateways" if lang == "en" else "Passerelles",
        "protocols": "Protocols" if lang == "en" else "Protocoles"
    }

    return html.Div([
        html.H2(f"🏠 {t['title']}", className="mb-4"),
        dbc.Row([
            dbc.Col(dbc.Card(dbc.CardBody([html.H4(t["clients"]), html.H2("3")])), width=3),
            dbc.Col(dbc.Card(dbc.CardBody([html.H4(t["devices"]), html.H2("8")])), width=3),
            dbc.Col(dbc.Card(dbc.CardBody([html.H4(t["gateways"]), html.H2("2")])), width=3),
            dbc.Col(dbc.Card(dbc.CardBody([html.H4(t["protocols"]), html.H2("3")])), width=3)
        ], className="mb-4"),
        html.Hr(),
        html.P(t["subtitle"])
    ])
