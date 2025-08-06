from dash import Dash, html, dcc,dash
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output, State
from pages import home, clients, devices, protocols, gateways, settings
import time
import threading

# App Dash
app = Dash(
    __name__,
    suppress_callback_exceptions=True,
    
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/font/bootstrap-icons.css",
        "/assets/style.css"
    ],
    assets_folder="assets"
)
app.title = "Pro IoT Dashboard"

# Layout principal
app.layout = html.Div(
    id="app-wrapper",
    children=[
        dcc.Location(id="url"),
        dcc.Store(id="lang-store", data="en"),
        dcc.Store(id="theme-store", data="dark"),
        dcc.Store(id="sidebar-state", data="expanded"),

        html.Div(
            id="main-container",
            className="dark-mode",
            children=[
                dbc.Row([
                    dbc.Col([
                        html.Div([
                            html.Div(
                                html.Button(
                                    html.I(className="bi bi-three-dots"),
                                    id="sidebar-toggle",
                                    className="toggle-btn"
                                ),
                                className="toggle-btn-container"
                            ),

                            # Logo
                            html.Div(
                                html.Img(src="/assets/logo.png", className="logo-img"),
                                className="logo-container logo-wrapper"
                            ),

                            html.H3("IoT Dashboard", className="text-center mt-3 text-white"),
                            html.Hr(className="sidebar-hr"),

                            # Sélecteur de langue
                            html.Div([
                                html.Label("Language", className="text-white mb-2"),
                                dcc.RadioItems(
                                    id="lang-switch",
                                    options=[
                                        {"label": "🇬🇧 English", "value": "en"},
                                        {"label": "🇫🇷 Français", "value": "fr"}
                                    ],
                                    value="en",
                                    labelStyle={"display": "block", "marginBottom": "10px"},
                                    className="text-white"
                                )
                            ], className="mt-4 lang-selector"),

                            html.Hr(className="sidebar-hr"),

                            html.Div([
                                html.I(
                                    id="theme-icon",
                                    className="bi bi-moon-fill theme-icon",
                                    style={"fontSize": "1.2rem", "cursor": "pointer"}
                                )
                            ], className="d-flex justify-content-center mt-3"),

                            html.Hr(className="sidebar-hr"),

                            dbc.Nav(id="sidebar-nav", vertical=True, pills=True)
                        ], className="sidebar-content")
                    ], width=2, className="sidebar", id="sidebar"),
                    dbc.Col(
                        id="page-content",
                        width=10,
                        className="main-content"
                    )
                ])
            ]
        )
    ]
)

#  Scheduler 
run_alert_scheduler = True
def schedule_inactive_check():
    def run():
        from utils import check_all_devices_inactivity
        while True:
            print("🔁 Vérification des capteurs inactifs...")
            check_all_devices_inactivity()
            time.sleep(600)#chaque 600s ou 10 min 
    global run_alert_scheduler
    if run_alert_scheduler:
        print("🟢 Scheduler lancé")
        threading.Thread(target=run, daemon=True).start()
        run_alert_scheduler = False


@app.callback(
    [Output("main-container", "className"),
     Output("theme-icon", "className"),
     Output("theme-store", "data")],
    Input("theme-icon", "n_clicks"),
    State("theme-store", "data"),
    prevent_initial_call=True
)
def toggle_theme(n_clicks, current_theme):
    if current_theme == "dark":
        return "light-mode", "bi bi-sun-fill theme-icon", "light"
    else:
        return "dark-mode", "bi bi-moon-fill theme-icon ", "dark"


@app.callback(
    [Output("sidebar", "className"),
     Output("page-content", "className"),
     Output("sidebar-state", "data")],
    Input("sidebar-toggle", "n_clicks"),
    State("sidebar-state", "data")
)
def toggle_sidebar(n_clicks, current_state):
    if n_clicks is None or current_state == "expanded":
        return "sidebar minimized", "main-content minimized", "minimized"
    return "sidebar", "main-content", "expanded"


@app.callback(
    Output("lang-store", "data"),
    Input("lang-switch", "value")
)
def update_lang_store(lang):
    return lang


@app.callback(
    Output("sidebar-nav", "children"),
    [Input("lang-switch", "value"),
     Input("sidebar-state", "data")]
)
def update_sidebar(lang, sidebar_state):
    labels = {
        "home": "Home" if lang == "en" else "Accueil",
        "clients": "Clients",
        "devices": "Devices" if lang == "en" else "Appareils",
        "protocols": "Protocols" if lang == "en" else "Protocoles",
        "gateways": "Gateways" if lang == "en" else "Passerelles",
        "settings": "Settings" if lang == "en" else "Paramètres"
    }
    icons = {
        "home": "bi-house-door",
        "clients": "bi-people",
        "devices": "bi-cpu",
        "protocols": "bi-diagram-3",
        "gateways": "bi-hdd-network",
        "settings": "bi-gear"
    }
    return [
        dbc.NavLink([
            html.I(className=f"{icons[key]} me-2"),
            html.Span(labels[key], className="nav-link-text")
        ], href=f"/{key}" if key != "home" else "/", active="exact", className="nav-link-item")
        for key in labels
    ]

@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname")
)
def display_page(pathname):
    return {
        "/": home.layout,
        "/clients": clients.layout,
        "/devices": devices.layout,
        "/protocols": protocols.layout,
        "/gateways": gateways.layout,
        "/settings": settings.layout
    }.get(pathname, home.layout)

devices.register_device_callbacks(app)
schedule_inactive_check()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=True)
