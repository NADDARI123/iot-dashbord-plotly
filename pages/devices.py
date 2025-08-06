from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd
from utils import get_device_trames, get_all_devices, clean_signal_df, state, format_duration, generate_alert_boxes
import pytz
from datetime import datetime
import math
import plotly.express as px
import dash_daq as daq

# Layout
paris_tz = pytz.timezone("Europe/Paris")
today = datetime.now(paris_tz).date()

layout = html.Div([
    html.H2(f"Devices", className="mb-4"),
    dbc.Row([
        dbc.Col([
            html.Label([
                html.Span(
                    html.I(className="bi bi-funnel"),
                    className="icon-circle me-2"
                ),
                "Sélectionner un device :"
            ], className="label-with-icon"),

            dcc.Dropdown(
                id="device-dd",
                options=[{"label": dev, "value": dev} for dev in get_all_devices()],
                placeholder="Choisir un device...",
                searchable=True,
                clearable=True,
                style={"width": "100%"},
                className="styled-dropdown",
            )
        ], md=6),
        dbc.Col([
            html.Div([
                html.Label([
                    html.Span(
                        html.I(className="bi bi-calendar "),
                        className="icon-circle me-2"
                    ),
                    "Sélectionner une date :"
                ], className="label-with-icon"),
                dcc.DatePickerSingle(
                    id="date-picker",
                    date=today.isoformat(),
                    display_format="DD/MM/YYYY",
                    className="custom-date-picker",
                )
            ], className="d-flex flex-column")  
        ], md=6)
    ], className="mb-3 g-2"),

    # Fast refresh interval (1 second)
    dcc.Interval(id="fast-refresh", interval=1000, n_intervals=0),
    
    # Slow refresh interval (9 minutes)
    dcc.Interval(id="slow-refresh", interval=9*60*1000, n_intervals=0),
    html.Div(id="device-alerts", className="mb-4"),
    html.Br(),
    html.Div(id="fast-update-components", className="mb-4"),
    html.Div(id="device-output")
])

def gauge_chart(title, value, min_val, max_val, seuil_critique, text_color="white", bg_color="#021A37"):
    if value is None:
        return None

    if seuil_critique < 0:
        color_ranges = {
            "red": [min_val, seuil_critique],
            "green": [seuil_critique, max_val]
        }
    else:
        color_ranges = {
            "green": [min_val, seuil_critique],
            "red": [seuil_critique, max_val]
        }

    return daq.Gauge(
        color={"gradient": True, "ranges": color_ranges},
        value=value,
        label=title,
        min=min_val,
        max=max_val,
        showCurrentValue=True,
        size=200,
        style={
            "margin": "auto",
            "backgroundColor": bg_color,
            "color": text_color,
            "fontSize": "20px",
            "textAlign": "center",
        }
    )

def get_latest_value(df, field, default=0):
    try:
        filtered = df[df["_field"] == field]["_value"]
        if filtered.empty:
            return default
        return float(filtered.iloc[-1])
    except Exception as e:
        print(f"⚠️ Erreur récupération {field} : {e}")
        return default

def create_rssi_graph(df_rssi, text_color="white", axis_color="white", grid_color="#333333"):
    df_rssi = df_rssi.copy()
    df_rssi["_time"] = pd.to_datetime(df_rssi["_time"])
    df_rssi = clean_signal_df(df_rssi, "_value")

    if df_rssi.empty:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(
            x=df_rssi["_time"],
            y=df_rssi["_value"],
            mode="lines",
            name="RSSI (dBm)",
            line=dict(color="deepskyblue")
    ))
    steps = 10  
    intervale = (-120, -90)
    step_height = (intervale[1] - intervale[0]) / steps  

    for i in range(steps):
        start = intervale[0] + i * step_height
        end = start + step_height
        opacity = 1 - i * (1 / steps)  
        fig.add_hrect(
            y0=start,
            y1=end,
            fillcolor="#f70706",  
            opacity=opacity,
            layer="below",
            line_width=0
        )
    fig.add_trace(go.Scatter(
        x=[None], y=[None],  
        mode="lines",
        line=dict(color="#f70706", width=10),
        name="Zone critique – Perte probable"
    ))

    fig.update_layout(
        title=dict(text="RSSI (dBm)", font=dict(color=text_color, size=20), x=0.5),
        height=450,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            title=dict(text="Heure", font=dict(color=text_color)),
            linecolor=axis_color,
            gridcolor=grid_color,
            tickfont=dict(color=text_color)
        ),
        yaxis=dict(
            title=dict(text="RSSI (dBm)", font=dict(color=text_color)),
            linecolor=axis_color,
            gridcolor=grid_color,
            tickfont=dict(color=text_color)
        ),
        font=dict(color=text_color),
        legend=dict(
        orientation="h",        
        yanchor="bottom",
        y=-0.4,                 
        xanchor="center",
        x=0.5
    )
    )

    return fig

def create_snr_graph(df_snr, text_color="white", axis_color="white", grid_color="#333333"):
    df_snr = df_snr.copy()
    df_snr["_time"] = pd.to_datetime(df_snr["_time"]) 
    df_snr = clean_signal_df(df_snr, "_value")

    if df_snr.empty:
        return None
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df_snr["_time"],
        y=df_snr["_value"],
        mode="lines",
        name="SNR",
        line=dict(color="deepskyblue")
    ))
    
    steps = 10  
    intervale = (-20, 0)
    step_height = (intervale[1] - intervale[0]) / steps 

    for i in range(steps):
        start = intervale[0] + i * step_height
        end = start + step_height
        opacity = 1 - i * (1 / steps)  
        fig.add_hrect(
            y0=start,
            y1=end,
            fillcolor="#f70706",  
            opacity=opacity,
            layer="below",
            line_width=0
        )
    fig.add_trace(go.Scatter(
        x=[None], y=[None],  
        mode="lines",
        line=dict(color="#f70706", width=10),
        name=" Zone critique : Très bruité"
    ))

    fig.update_layout(
        margin=dict(t=80),
        title=dict(text="SNR (dB)", font=dict(color=text_color), x=0.5),
        height=450,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            title=dict(text="Heure", font=dict(color=text_color)),
            linecolor=axis_color,
            gridcolor=grid_color,
            tickfont=dict(color=text_color)
        ),
        yaxis=dict(
            title=dict(text="SNR", font=dict(color=text_color)),
            linecolor=axis_color,
            gridcolor=grid_color,
            tickfont=dict(color=text_color)
        ),
        font=dict(color=text_color),
        legend=dict(
        orientation="h",        
        yanchor="bottom",
        y=-0.4,                 
        xanchor="center",
        x=0.5
    )
)

    return fig

# Callbacks
def register_device_callbacks(app):
    @app.callback(
        Output("fast-update-components", "children"),
        Input("device-dd", "value"),
        Input("date-picker", "date"),
        Input("fast-refresh", "n_intervals"),
        State("theme-store", "data"))
    def update_fast_components(device, selected_date, _, current_theme=None):
        if not device or not selected_date:
            return None
            
        df_last = get_device_trames(device, None)
        status, delta_sec, latest_freq, card_status_class, _ = state(df_last)
        paris_tz = pytz.timezone("Europe/Paris")

        if isinstance(selected_date, str):
            selected_date = pd.to_datetime(selected_date).tz_localize(paris_tz)
        else:
            selected_date = selected_date.tz_convert(paris_tz)

        # Maintenant tu peux faire :
        is_today = selected_date.date() == datetime.now(paris_tz).date()
        info_cards = dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardHeader([
                    html.I(className="bi bi-cpu me-2"), 
                    "Nom du device"
                ], className="card-header-custom"),
                dbc.CardBody(html.H4(device, className="card-title"))
            ]), width=4, className="h-90 card-status"),

            dbc.Col(dbc.Card([
                dbc.CardHeader([
                    html.I(className="bi bi-activity me-2"),  
                    "Statut"
                ], className="card-header-custom"),
                dbc.CardBody(
                    html.H3(status, className="card-title") if is_today
                    else html.Div("Non applicable pour une date passée", className="card-status")
                             
                             )
            ], className=card_status_class), width=4, className="h-90 card-status"),

            dbc.Col(dbc.Card([
                dbc.CardHeader([
                    html.I(className="bi bi-clock-history me-2"),  
                    "Temps écoulé"
                ], className="card-header-custom"),
                dbc.CardBody(
                    html.H3(format_duration(delta_sec), className="card-title") if is_today
                    else html.Div("Non applicable pour une date passée", className="card-status")
                )
            ]), width=4, className="h-90 card-status")
         
        ], className="mb-4 justify-content-evenly align-items-stretch")
   

        return html.Div([
            info_cards,
        ])


    @app.callback(
        Output("device-output", "children"),
        Output("device-alerts", "children"),
        Input("device-dd", "value"),
        Input("date-picker", "date"),
        Input("slow-refresh", "n_intervals"),
        Input("theme-store", "data")
        )
    def update_slow_components(device, selected_date, _, current_theme):
        alert_boxes = []
        if current_theme == "dark":
            text_color = "white"
            bg_color = "rgb(2, 26, 55)"
            axis_color = "white"
            grid_color = "#333333"
            bar_color = "rgb(4 ,194 ,159)"
            title_color= "white"
        else:
            text_color = "black"
            bg_color = '#f8f9fa'
            axis_color = "black"
            grid_color = "#cccccc"
            bar_color = "rgb(75, 150, 200)"
            title_color = "rgb(3, 34, 78)"

        if not device:
            return html.Div("🔍 Veuillez sélectionner un device."), []
        if not selected_date:
            return html.Div("📅 Veuillez sélectionner une date.")

        paris_tz = pytz.timezone("Europe/Paris")
        if isinstance(selected_date, str):
            selected_date = pd.to_datetime(selected_date) 
        if selected_date.tzinfo is None:
            selected_date = selected_date.tz_localize(paris_tz)
        else:
            selected_date = selected_date.tz_convert(paris_tz)
        
        no_data_msg = html.Div("❌ Aucune donnée trouvée pour ce device.", className="alert alert-warning")
        no_data_date_msg = html.Div("📅 Aucune donnée pour cette date.", className="alert alert-info")
      
        df = get_device_trames(device, selected_date)
        df_day = get_device_trames(device, selected_date)
        df_last = get_device_trames(device, None)

        if not df.empty:
            df["_time"] = pd.to_datetime(df["_time"], utc=True).dt.tz_convert(paris_tz)
        if not df_day.empty:
            df_day["_time"] = pd.to_datetime(df_day["_time"], utc=True).dt.tz_convert(paris_tz)
        if not df_last.empty:
            df_last["_time"] = pd.to_datetime(df_last["_time"], utc=True).dt.tz_convert(paris_tz)

        latest_freq = get_latest_value(df_day, "freq")
        fcntup = get_latest_value(df_last, "FCntUp")
        rssi = get_latest_value(df_day, "rssi")
        snr = get_latest_value(df_day, "snr")
        sf_value = get_latest_value(df_day, "SF")
        sf = int(sf_value) if sf_value is not None else None
        
        if df.empty or "_time" not in df.columns:
            last_time = None
        else:
            df["_time"] = pd.to_datetime(df["_time"])  
            last_time = df["_time"].max()

        if pd.notna(last_time):
            last_time_str = last_time.strftime('%Y-%m-%d %H:%M:%S')
        else:
            last_time_str = "Aucune trame"

        if df.empty:
            return no_data_msg, html.Div()
        
        if df_day.empty:
            return no_data_date_msg, html.Div()
        
        _, delta_sec, latest_freq, _, _ = state(df_day)

        df_received = df[df["_field"] == "received"].copy()
        df_received["_time"] = pd.to_datetime(df_received["_time"], utc=True).dt.tz_convert(paris_tz)
        df_received["minute"] = df_received["_time"].dt.floor("1min")
        count_by_minute = df_received.groupby("minute").size().reset_index(name="count")

        df_times = df_received.copy()
        df_times = df_times.sort_values("_time")
        df_times["delta"] = df_times["_time"].diff().dt.total_seconds()
        df_times["hour"] = df_times["_time"].dt.floor("1h")

        avg_delta = df_times["delta"].mean()
        max_delta = df_times["delta"].max()

        if latest_freq is not None and not math.isnan(latest_freq):
            freq_str = f"{int(latest_freq/60)} min" if latest_freq >= 60 else f"{int(latest_freq)} sec"
        else:
            freq_str = "inconnue"

        if avg_delta is not None and not math.isnan(avg_delta):
            avg_delta_str = f"{int(avg_delta/60)} min" if avg_delta >= 60 else f"{int(avg_delta)} sec"
        else:
            avg_delta_str = "Non calculé"

        if max_delta is not None and not math.isnan(max_delta):
            max_delta_str = f"{int(max_delta/60)} min" if max_delta >= 60 else f"{int(max_delta)} sec"
        else:
            max_delta_str = " Non calculé"

        fcntup_df = df_day[df_day["_field"] == "FCntUp"]
        fcntup_clean = clean_signal_df(fcntup_df, "_value")
        fcntup_value = fcntup_clean["_value"].iloc[-1] if not fcntup_clean.empty else None

        kpi_box = html.Div([
            html.H5([
                html.I(className="bi bi-boxes icon-blue me-2"),
                "Résumé des transmissions du jour"
            ], className="mb-3"),

            html.Div([
                html.I(className="bi bi-puzzle icon-blue me-2 "),
                html.Span("	Temps de réponse attendu : "),
                html.Strong(freq_str)
            ], className="kpi-item"),

            html.Div([
                html.I(className="bi bi-puzzle icon-blue me-2 "),
                html.Span("Temps de réponse moyen observé : "),
                html.Strong(avg_delta_str)
            ], className="kpi-item"),

            html.Div([
                html.I(className="bi bi-puzzle icon-blue me-2 "),
                html.Span("Temps de réponse maximum observé :"),
                html.Strong(max_delta_str)
            ], className="kpi-item"),

            html.Div([
                html.I(className="bi bi-puzzle icon-blue me-2 "),
                html.Span("Horodatage de la dernière trame reçue : "),
                html.Strong(last_time_str)
            ], className="kpi-item"),

            html.Div([
                html.I(className="bi bi-puzzle icon-blue me-2 "),
                html.Span("Trames reçues (FCntUp du jour) : "),
                html.Strong(int(fcntup_value))
            ], className="kpi-item") if fcntup_value is not None else ""
        ], className="kpi-box")

        bar_graph = html.Div([
            dcc.Graph(
                figure=go.Figure(
                    data=[
                        go.Bar(
                            x=count_by_minute["minute"],
                            y=count_by_minute["count"],
                            marker=dict(color=bar_color),
                            marker_line_width=0.05
                        )
                    ],
                    layout=go.Layout(
                        plot_bgcolor=bg_color,
                        paper_bgcolor=bg_color,
                        font=dict(color=text_color),
                        xaxis=dict(
                            title=dict(text="Temps (heure locale)", font=dict(color=text_color)),
                            linecolor=axis_color,
                            gridcolor=grid_color,
                            tickfont=dict(color=text_color)
                        ),
                        yaxis=dict(
                            title=dict(text="Nombre de trames", font=dict(color=text_color)),
                            linecolor=axis_color,
                            gridcolor=grid_color,
                            tickfont=dict(color=text_color)
                        ),
                        margin=dict(l=40, r=40, t=60, b=40),
                        title={
                            "text": "Nombre de trames reçues par minute",
                            "font": {
                                "size": 20,
                                "color": title_color
                            },
                            "x": 0.5
                        },
                    )
                )
            )
        ], className="graph-container")
            
        delta_fig = go.Figure()
        delta_fig.add_trace(go.Scatter(
            x=df_times["_time"], 
            y=df_times["delta"],
            mode="lines+markers",
            name="Délai entre trames",
            line=dict(color=bar_color)
        ))

        delta_fig.update_layout(
            xaxis_title="Heure locale",
            yaxis_title="Temps (secondes)",
            plot_bgcolor=bg_color,
            paper_bgcolor=bg_color,    
            font=dict(color=text_color),
            margin=dict(l=40, r=40, t=60, b=40),
            xaxis=dict(
                linecolor=axis_color,
                gridcolor=grid_color,
                tickfont=dict(color=text_color),
            ),
            yaxis=dict(
                linecolor=axis_color,
                gridcolor=grid_color,
                tickfont=dict(color=text_color),
            ),
            title={
                "text": "Temps entre trames",
                "font": {
                    "size": 20,
                    "color": title_color  
                },
                "x": 0.5
            }
        )

        delta_graph = html.Div([
            dcc.Graph(
                figure=delta_fig,
            )
        ], className="graph-container")  

        # Hourly data graph
        hourly_data = df_times.groupby("hour").size().reset_index(name="count")

        hourly_fig = go.Figure([
            go.Bar(
                x=hourly_data["hour"],
                y=hourly_data["count"],
                marker=dict(color=bar_color)  
            )
        ])

        hourly_fig.update_layout(
            xaxis=dict(
                title=dict(text="Heure locale", font=dict(color=text_color)),
                tickfont=dict(color=text_color),
                linecolor=axis_color,
                gridcolor=grid_color
            ),
            yaxis=dict(
                title=dict(text="Nombre de trames", font=dict(color=text_color)),
                tickfont=dict(color=text_color),
                linecolor=axis_color,
                gridcolor=grid_color
            ),
            plot_bgcolor=bg_color,
            paper_bgcolor=bg_color,
            font=dict(color=text_color),
            margin=dict(l=40, r=40, t=60, b=40),
            title={
                "text": "Nombre de trames reçues par heure",
                "font": {
                    "size": 20,
                    "color": title_color
                },
                "x": 0.5
            }
        )

        hourly_graph = html.Div([
            dcc.Graph(id="bar-graph",figure=hourly_fig)
        ], className="graph-container")

        # Signal quality gauges
        rssi_df = df_day[df_day["_field"] == "rssi"]
        snr_df = df_day[df_day["_field"] == "snr"]
        sf_df = df_day[df_day["_field"] == "SF"]
        rssi_clean = clean_signal_df(rssi_df, "_value")
        snr_clean = clean_signal_df(snr_df, "_value")
        sf_clean = clean_signal_df(sf_df, "_value")
        rssi_value = rssi_clean["_value"].iloc[-1] if not rssi_clean.empty else None
        snr_value = snr_clean["_value"].iloc[-1] if not snr_clean.empty else None
        sf_value = sf_clean["_value"].iloc[-1] if not sf_clean.empty else None
        rssi_gauge = gauge_chart("RSSI dBm", rssi_value, -120, -30, -105, text_color, bg_color)
        snr_gauge = gauge_chart("SNR dB", snr_value, -20, 20, -7.5, text_color, bg_color)
        sf_gauge = gauge_chart("SF", sf_value, 6, 13, 11, text_color, bg_color)

        # Alerts
        alert_boxes = generate_alert_boxes(
            df=df_day,
            device=device,
            delta_sec=delta_sec,
            latest_freq=latest_freq,
            fcntup=fcntup,
            rssi=rssi,
            snr=snr,
            sf=sf,
            count_by_minute=count_by_minute,
        )
        
        # Signal graphs
        df_rssi = df_day[df_day["_field"] == "rssi"]
        df_snr = df_day[df_day["_field"] == "snr"]
        rssi_fig = create_rssi_graph(df_rssi, text_color=text_color, axis_color=axis_color, grid_color=grid_color)
        snr_fig = create_snr_graph(df_snr, text_color=text_color, axis_color=axis_color, grid_color=grid_color)

        signal_columns = []
        if rssi_fig:  
            signal_columns.append(
                dbc.Col(dcc.Graph(figure=rssi_fig, id="rssi-graph"), width=6)
            )
        if snr_fig:  
            signal_columns.append(
                dbc.Col(dcc.Graph(figure=snr_fig, id="snr-graph"), width=6)
            )
        
        signal_section = html.Div([
            html.H4("Signal (RSSI / SNR)"),
            dbc.Row(signal_columns)
        ]) if signal_columns else html.Div()

        return html.Div([
            html.Div(kpi_box, className="mb-4"),
            
            dbc.Row([
                dbc.Col(bar_graph, md=6),
                dbc.Col(hourly_graph, md=6)
            ], className="mb-4"),

            dbc.Row([
                dbc.Col(delta_graph, md=12),
            ], className="mb-4"),
           
            html.Hr(),
            signal_section, 
            dbc.Row([
                dbc.Col(rssi_gauge, md=4),
                dbc.Col(snr_gauge, md=4),
                dbc.Col(sf_gauge, md=4)
            ], className="mb-4"),
            html.Hr(),
        ], className="container-fluid", style={"padding": "30px"}), alert_boxes