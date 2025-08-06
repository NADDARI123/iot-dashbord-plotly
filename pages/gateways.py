from dash import html, dcc, Output, Input, callback
import dash_bootstrap_components as dbc

layout = html.Div([
    dcc.Store(id="lang-store"),
    html.Div(id="gateways-content")
])

@callback(
    Output("gateways-content", "children"),
    Input("lang-store", "data")
)
def render_gateways(lang):
    title = "Gateways Status" if lang == "en" else "Statut des passerelles"
    line1 = "Gateway 1 — Online (RSSI: -70dB, SNR: 10)" if lang == "en" else "Passerelle 1 — En ligne (RSSI : -70dB, SNR : 10)"
    line2 = "Gateway 2 — Offline" if lang == "en" else "Passerelle 2 — Hors ligne"
    button = "Restart Gateway" if lang == "en" else "Redémarrer la passerelle"
    return html.Div([
        html.H2(f"🌐 {title}"),
        html.Ul([
            html.Li(line1),
            html.Li(line2)
        ]),
        dbc.Button(button, color="danger", className="mt-3")
    ])
