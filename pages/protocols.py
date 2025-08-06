from dash import html, dcc, Input, Output, callback
import dash_bootstrap_components as dbc
import pandas as pd
from utils import get_device_trames, get_all_protocals, state, get_devices_by_protocol, format_duration, generate_alert_boxes
from datetime import datetime
import pytz

paris_tz = pytz.timezone("Europe/Paris")
today = datetime.now(paris_tz).date()

layout = html.Div([
    html.H2(f"Protocols", className="mb-4"),
    dbc.Row([
        dbc.Col([
             html.Label([
                    html.Span(
                        html.I(className="bi bi-compass"), 
                        className="icon-circle me-2"
                    ),
                   "Sélection du protocole:"
                ],className="label-with-icon"),
           
            dcc.Dropdown(
                id="protocol-dd",
                options=[{"label": dev, "value": dev} for dev in get_all_protocals()],
                placeholder="Choisir un protocole...",
                searchable=True,
                clearable=True,
                style={"width": "100%"},
                className="styled-dropdown",
                
            ),
        ], md=3, className="hover-red-column"),
 
        dbc.Col([
               html.Label([
                    html.Span(
                        html.I(className="bi bi-activity"), 
                        className="icon-circle me-2"
                    ),
                    "Statut de l’appareil"
                    #"État du device :"
                ],className="label-with-icon"),
            dcc.Dropdown(
                id="etat-filter",
                options=[
                    {"label": "Actif", "value": "🟢 Actif"},
                    {"label": "En retard", "value": "🟠 En retard"},
                    {"label": "Inactif", "value": "🔴 Inactif"},
                ],
                placeholder="Tous les états",
                multi=True,
                style={"width": "100%"},
                className="styled-dropdown",
            )
        ], md=3, className="hover-red-column"),
        dbc.Col([
                html.Label([
                    html.Span(
                        html.I(className="bi bi-info"), 
                        className="icon-circle me-2"
                    ),
                    "Alertes :"
                ], className="label-with-icon"),
            dcc.Dropdown(
                id="alert-filter",
                options=[
                    {"label": " Avec alertes", "value": "with"},
                    {"label": " Sans alertes", "value": "without"},
                ],
                placeholder="Tous les devices",
                clearable=True,
                value=None,
                style={"width": "100%"},
                className="styled-dropdown",
            )
        ], md=3, className="hover-red-column"),

        dbc.Col([
              html.Label([
                    html.Span(
                        html.I(className="bi bi-funnel"), 
                        className="icon-circle me-2 "
                    ),
                    "Trier par :"
                ],className="label-with-icon"),
            dcc.Dropdown(
                id="sort-option",
                options=[
                    {"label": "Dernière trame", "value": "last"},
                    {"label": "Nom A-Z", "value": "alpha"},
                ],
                value="last",
                clearable=False,
                style={"width": "100%"},
                className="styled-dropdown",
            )
        ], md=3, className="hover-red-column"),

    ]),

    html.Br(),
    html.Div(id="protocol-table-container"),
    dcc.Interval(id="refresh-interval", interval=10000, n_intervals=0),
])
def get_status_badge(status):
    if status.startswith(("🟢", "🟠", "🔴")):
        label = status.split(maxsplit=1)[1]
    else:
        label = status
    
    mapping = {
        "Actif": "my-badge-success",
        "En retard": "my-badge-warning",
        "Inactif": "my-badge-danger"
    }
    css_class = mapping.get(label, "my-badge-secondary")
    
    return dbc.Badge(label, className=f"me-1 {css_class}", pill=True)

def stringify_alert(alert):
    if isinstance(alert, dbc.Alert):
        children = alert.children
        if isinstance(children, str):
            return children
        elif isinstance(children, list):
            return " | ".join(str(c) for c in children if isinstance(c, str))
        else:
            return str(children)
    else:
        return str(alert)

@callback(
    Output("protocol-table-container", "children"),
    Input("protocol-dd", "value"),
    Input("etat-filter", "value"),
    Input("alert-filter", "value"),
    Input("sort-option", "value"),
    Input("refresh-interval", "n_intervals")
)
def update_table(protocol, etat_filter, alert_filter, sort_option, _):
    if not protocol:
        return html.Div("ℿ Veuillez sélectionner un protocole.")

    filtered_devices = get_devices_by_protocol(protocol)
    if not filtered_devices:
        return html.Div(f"Aucun device trouvé pour le protocole {protocol}.")

    rows = []
    device_infos = []

    for dev in filtered_devices:
        df = get_device_trames(dev)
        if df.empty:
            continue

        try:
            df_fcntup = df[df["_field"] == "FCntUp"]
            fcntup = df_fcntup["_value"].iloc[-1] if not df_fcntup.empty else None

            df_rssi = df[df["_field"] == "rssi"]
            rssi = df_rssi["_value"].iloc[-1] if not df_rssi.empty else None

            df_snr = df[df["_field"] == "snr"]
            snr = df_snr["_value"].iloc[-1] if not df_snr.empty else None

            df_sf = df[df["_field"] == "SF"]
            sf = df_sf["_value"].iloc[-1] if not df_sf.empty else None

            if not df_fcntup.empty:
                df_fcntup = df_fcntup.copy()
                df_fcntup["_time"] = pd.to_datetime(df_fcntup["_time"])
                df_fcntup["_minute"] = df_fcntup["_time"].dt.floor("min")
                count_by_minute = df_fcntup.groupby("_minute").size().reset_index(name="count")
            else:
                count_by_minute = pd.DataFrame(columns=["_minute", "count"])

            status, delta_sec, freq, _, last_trame = state(df)
            alert_boxes = generate_alert_boxes(
                df, device=dev, delta_sec=delta_sec, latest_freq=freq,
                fcntup=fcntup, rssi=rssi, snr=snr, sf=sf, count_by_minute=count_by_minute
            )

            alert_texts = [stringify_alert(box) for box in alert_boxes] if alert_boxes else []
            device_infos.append({
                "dev": dev,
                "status": status,
                "last_trame": last_trame,
                "delta": format_duration(delta_sec),
                "alert_texts": alert_texts,
                "alert_count": len(alert_boxes),
                "link": dcc.Link(" Voir", href=f"/devices?device={dev}")
            })
        except IndexError:
            continue

    if etat_filter:
        device_infos = [d for d in device_infos if d["status"] in etat_filter]
    
    if sort_option == "last":
        device_infos.sort(key=lambda x: x["last_trame"], reverse=True)
    elif sort_option == "alpha":
        device_infos.sort(key=lambda x: x["dev"].lower())

    elif sort_option == "alpha":
        device_infos.sort(key=lambda x: x["dev"].lower())

    if alert_filter == "with":
        device_infos = [d for d in device_infos if d["alert_count"] > 0]
    elif alert_filter == "without":
        device_infos = [d for d in device_infos if d["alert_count"] == 0]
  
    for info in device_infos:
        rows.append(html.Tr([
            html.Td(info["dev"]),
            html.Td(get_status_badge(info["status"]), className="text-center align-middle"),
            html.Td(info["last_trame"].strftime('%Y-%m-%d %H:%M:%S') if info["last_trame"] else "?"),
            html.Td(info["delta"]),
            html.Td(
                    [
                        html.Div(text) 
                        for text in info["alert_texts"]
                    ] or html.Div("Aucune"),
                    className="text-start"
                ),

             html.Td(info["link"])
     ]))

    if not rows:
        return html.Div("Aucun device ne correspond aux critères.")

    return dbc.Table([
        html.Thead(html.Tr([
            html.Th([
                html.I(className="bi bi-person-vcard me-1"),  #bi bi-modem
                "ID du dispositif"
            ], className="text-center"),
            html.Th([
                html.I(className="bi bi-clipboard2-check me-1"),  
                "Statut"
            ], className="text-center"),
            html.Th([
                html.I(className="bi bi-clock me-1"),  
                "Dernière trame reçue"
                
            ],className="text-center"),
            html.Th([
                html.I(className="bi bi-hourglass-split me-1"), 
                "Délai depuis dernière trame"
            ] ,className="text-center"),
             html.Th([
                html.I(className="bi bi-exclamation-diamond me-1"), 
                "Alertes actives"
                
            ],className="text-center"),
             html.Th([
                html.I(className="bi bi-link-45deg me-1"),  
                "Détails"
                
            ],className="text-center"),
           
        ])),
        html.Tbody(rows)
    ] ,bordered=True, striped=True, hover=True, responsive=True,className="mt-3 table-sm table-striped table-hover table-custom")
