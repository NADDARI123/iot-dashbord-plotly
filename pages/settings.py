from dash import html, dcc, Output, Input, callback
import dash_bootstrap_components as dbc

layout = html.Div([
    dcc.Store(id="lang-store"),
    html.Div(id="settings-content")
])

@callback(
    Output("settings-content", "children"),
    Input("lang-store", "data")
)
def render_settings(lang):
    title = "Settings" if lang == "en" else "Paramètres"
    options = [
        {"label": "Enable Notifications", "value": 1} if lang == "en" else {"label": "Activer les notifications", "value": 1},
        {"label": "Dark Mode", "value": 2} if lang == "en" else {"label": "Mode sombre", "value": 2}
    ]
    return html.Div([
        html.H2(f"⚙️ {title}"),
        dbc.Checklist(
            options=options,
            value=[2],
            switch=True
        )
    ])
