from dash import html, dcc
import dash_bootstrap_components as dbc
from dash.dependencies import Input, Output
import dash

# Composant bascule de thème
def ThemeToggle():
    return html.Div([
        html.Label("🎨 Mode thème :", className="mt-4 text-light"),
        dcc.RadioItems(
            id='theme-toggle',
            options=[
                {'label': 'Clair', 'value': 'BOOTSTRAP'},
                {'label': 'Sombre', 'value': 'CYBORG'}
            ],
            value='BOOTSTRAP',
            labelStyle={'display': 'inline-block', 'marginRight': '10px'},
            inputStyle={"marginRight": "5px"},
            style={'color': 'white'}
        )
    ], className="mt-4")

# Callback dynamique de thème (à inclure dans app.py)
def register_theme_callbacks(app):
    @app.callback(
        Output(dash._dash_app.name + "_reload", "children"),
        Input("theme-toggle", "value"),
        prevent_initial_call=True
    )
    def switch_theme(theme_value):
        app.external_stylesheets = [dbc.themes.__getattr__(theme_value)]
        return None
