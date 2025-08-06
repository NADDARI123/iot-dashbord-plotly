import dash
from dash import html, dcc, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import pandas as pd
import numpy as np
import datetime

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.CYBORG])
app.title = "Pro IoT Dashboard"

CLIENTS = {
    "Client A": {
        "LoraWAN": ["Device A1", "Device A2"],
        "NB-IoT": ["Device A3"]
    },
    "Client B": {
        "LoraWAN": ["Device B1"],
        "NB-IoT": ["Device B2", "Device B3"]
    },
    "Client C": {
        "Sigfox": ["Device C1"]
    }
}

SENSORS = ['Temperature', 'Humidity', 'Pressure', 'CO2', 'Light']

UNITS = {
    'Temperature': '°C',
    'Humidity': '%',
    'Pressure': 'hPa',
    'CO2': 'ppm',
    'Light': 'lux'
}

def generate_fake_data(device):
    now = datetime.datetime.now()
    timestamps = [now - datetime.timedelta(minutes=i) for i in reversed(range(20))]
    return pd.DataFrame({
        'Time': timestamps,
        'Temperature': np.random.uniform(20, 30, 20),
        'Humidity': np.random.uniform(40, 60, 20),
        'Pressure': np.random.uniform(1000, 1020, 20),
        'CO2': np.random.uniform(400, 800, 20),
        'Light': np.random.uniform(100, 1000, 20)
    })

def card_metric(sensor, value):
    return dbc.Card([
        dbc.CardBody([
            html.H5(sensor, className="card-title text-light"),
            html.H2(f"{value:.2f} {UNITS[sensor]}", className="text-info")
        ])
    ], className="bg-dark shadow")

def card_graph(sensor, df):
    fig = go.Figure(go.Scatter(x=df['Time'], y=df[sensor], mode='lines', line_shape='spline'))
    fig.update_layout(title=f"{sensor} Over Time", margin=dict(t=40), height=300, paper_bgcolor="#222", font_color="white")
    return dcc.Graph(figure=fig, config={'displayModeBar': False})

sidebar = html.Div([
    html.H3("IoT Dashboard", className="text-white text-center mb-4"),
    html.Hr(),
    dbc.Nav([
        dbc.NavLink("Client Management", href="#", active="exact"),
        dbc.NavLink("Device Management", href="#", active="exact"),
        dbc.NavLink("Protocol Overview", href="#", active="exact"),
        dbc.NavLink("Gateways", href="#", active="exact"),
        dbc.NavLink("Settings", href="#", active="exact")
    ], vertical=True, pills=True)
], style={"position": "fixed", "top": 0, "left": 0, "bottom": 0, "width": "250px", "backgroundColor": "#1c1e26", "padding": "20px"})

content = html.Div([
    html.Div([
        html.H2("📡 Professional IoT Monitoring", className="text-light mb-4"),
        dbc.Row([
            dbc.Col([
                html.Label("Client", className="text-light"),
                dcc.Dropdown(id="client-dropdown", options=[{"label": k, "value": k} for k in CLIENTS],
                             value="Client A", clearable=False)
            ], width=3),
            dbc.Col([
                html.Label("Protocol", className="text-light"),
                dcc.Dropdown(id="protocol-dropdown", clearable=False)
            ], width=3),
            dbc.Col([
                html.Label("Device", className="text-light"),
                dcc.Dropdown(id="device-dropdown", clearable=False)
            ], width=3)
        ], className="mb-4")
    ]),
    dcc.Interval(id='update-interval', interval=5000, n_intervals=0),
    html.Div(id="dashboard-area")
], style={"marginLeft": "270px", "padding": "20px"})

app.layout = html.Div([sidebar, content])

@app.callback(
    Output("protocol-dropdown", "options"),
    Output("protocol-dropdown", "value"),
    Input("client-dropdown", "value")
)
def update_protocols(client):
    protocols = list(CLIENTS[client].keys())
    return [{'label': p, 'value': p} for p in protocols], protocols[0]

@app.callback(
    Output("device-dropdown", "options"),
    Output("device-dropdown", "value"),
    Input("client-dropdown", "value"),
    Input("protocol-dropdown", "value")
)
def update_devices(client, protocol):
    current_devices = CLIENTS[client].get(protocol, [])
    options = [{'label': 'All Devices', 'value': 'ALL'}] + [{'label': d, 'value': d} for d in current_devices]
    return options, 'ALL'

@app.callback(
    Output("dashboard-area", "children"),
    Input("device-dropdown", "value"),
    Input("client-dropdown", "value"),
    Input("protocol-dropdown", "value"),
    Input("update-interval", "n_intervals")
)
def update_dashboard(device, client, protocol, _):
    if device == "ALL":
        devices = CLIENTS[client][protocol]
        return [
            html.H4(f"📦 Protocol: {protocol} — {len(devices)} Devices", className="text-light mb-3"),
            *[html.Div([
                html.H5(f"🔹 {dev}", className="text-info"),
                dbc.Row([dbc.Col(card_metric(s, generate_fake_data(dev)[s].iloc[-1])) for s in SENSORS], className="mb-4")
            ], className="mb-4") for dev in devices]
        ]
    else:
        df = generate_fake_data(device)
        return [
            html.H4(f"📟 Device: {device}", className="text-light mb-3"),
            dbc.Row([dbc.Col(card_metric(s, df[s].iloc[-1])) for s in SENSORS], className="mb-4"),
            dbc.Row([dbc.Col(card_graph(s, df)) for s in SENSORS])
        ]

if __name__ == "__main__":
    app.run(debug=True)
