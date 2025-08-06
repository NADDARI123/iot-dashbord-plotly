from dash import html, dcc, Input, Output, State, callback,ctx
from dash import no_update
from dash.exceptions import PreventUpdate
import plotly.graph_objects as go
from utils import get_protocols_by_client,state,get_device_trames
import plotly.graph_objects as go
import dash_bootstrap_components as dbc
from db_utils import (
    create_connection,
    get_devices_without_client,
    add_client,
    save_device_to_client,
    get_all_clients,
    delete_client_and_unassign_devices,
    get_device_counts_by_client
)

layout = html.Div([
    html.H3("Gestion des clients", className="mb-4"),
    dcc.Interval(
        id='refresh-devices-interval',
        interval=10*1000,  # Rafraîchit toutes les 5 secondes 5*1000
        n_intervals=0
    ),
    dcc.Interval(
        id='hide-alert-interval',
        interval=10*1000,
        n_intervals=0,
        disabled=True
    ),

    dcc.Interval(  
        id='hide-delete-alert-interval',
        interval=10*1000,
        n_intervals=0,
        disabled=True
    ),

    
    dcc.Tabs(
        id="tabs-clients",
        value="resume",
        children=[
            dcc.Tab(label="Résumé client", value="resume"),
            dcc.Tab(label="Client data", value="client"),
            dcc.Tab(label="Ajouter un client", value="add")
        ]
    ),
    dcc.Store(id="client-options-store"),
    dcc.Store(id="refresh-device-checklist-flag"),
    html.Div(id="tab-content-clients", className="mt-4"),
    dcc.Store(id="phantom-store"),
    dbc.Button(id="submit-client", style={"display": "none"}),
    html.Div(id="client-add-output", style={"display": "none"}),
    dbc.Input(id="client-name", style={"display": "none"}),
    dbc.Textarea(id="client-description", style={"display": "none"}),
    dcc.Checklist(id="device-checklist", style={"display": "none"}),
    dbc.Button(id="delete-client-btn", style={"display": "none"}),
    dcc.Dropdown(id="delete-client-dd", style={"display": "none"}),
    html.Div(id="delete-client-output", style={"display": "none"}),

])



@callback(
    Output("tab-content-clients", "children"),
    Input("tabs-clients", "value")
)
def render_tab_content(tab):
    if tab == "resume":
        return html.Div([
            html.H5("📋 Liste des clients enregistrés :"),
            html.P("(Ici tu afficheras une table ou des cartes avec les clients.)"),
              dbc.Row([
                dbc.Col(dbc.Card([
                    dbc.CardHeader("👥 Nombre total de clients"),
                    dbc.CardBody(html.H4(id="total-clients", className="card-title"))
                ], className="mb-4 shadow"), width=4),

                dbc.Col(dbc.Card([
                    dbc.CardHeader("📟 Nombre total de devices"),
                    dbc.CardBody(html.H4(id="total-devices", className="card-title"))
                ], className="mb-4 shadow"), width=4),

                dbc.Col(dbc.Card([
                    dbc.CardHeader("⚠️ Devices sans client"),
                    dbc.CardBody(html.H4(id="devices-without-client", className="card-title"))
                ], className="mb-4 shadow"), width=4),
            html.Br(),
       
            html.H5("📈 Vue globale des clients"),
            dcc.Graph(id="client-device-graph", style={"height": "400px"}),
            html.Hr(),
             dbc.Card([
                dbc.CardHeader("État global de tous les appareils"),
                dbc.CardBody(dcc.Graph(id="global-device-status-pie"))
            ], className="mb-4 shadow")
 
            ])
        ])
    
    elif tab == "client":
        return html.Div([
            html.H5("📈 Informations d’un client spécifique"),

            dbc.Row([
                dbc.Col([
                    dbc.Label("Sélectionner un client :", html_for="client-dd"),
                    dcc.Dropdown(
                        id="client-dd",
                        options=[],
                        placeholder="Choisir un client...",
                        clearable=True
                    )
                ], width=6)
            ], className="mb-4"),

            html.Div(id="client-info-output", className="mb-4"),

            html.Div(id="client-pie-chart-container"),
            html.H5("📊 État des appareils"),
             

        ])


    elif tab == "add":
        try:
            conn = create_connection()
            with conn.cursor() as cursor:
                clients = get_all_clients(cursor)
            conn.close()
        except Exception as e:
            return dbc.Alert(f"❌ Erreur chargement clients : {e}", color="danger")

        return html.Div([
            # 🔴 Section SUPPRIMER un client
            dbc.Card([
                dbc.CardHeader("🗑️ Supprimer un client existant"),
                dbc.CardBody([
                    dbc.Row([
                        dbc.Col([
                            dbc.Label("Sélectionner un client à supprimer"),
                            dcc.Dropdown(
                                id="delete-client-dd",
                                options=[],  
                                placeholder="Choisir un client...",
                                clearable=True
                            ),
                            dcc.Store(id="client-options-store"),
                            dbc.Button("Supprimer", id="delete-client-btn", color="danger", className="mt-3"),
                            html.Div(id="delete-client-output", className="mt-3")
                        ])
                    ])
                ])
            ], className="mb-4"),

            # 🟢 Section AJOUTER un client
            dbc.Card([
                dbc.CardHeader("📝 Créer un nouveau client"),
                dbc.CardBody([
                    dbc.Form([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Nom du client*", html_for="client-name"),
                                dbc.Input(id="client-name", type="text", required=True,
                                        placeholder="Ex: usine_sud", className="mb-3"),
                                
                                dbc.Label("Description", html_for="client-description"),
                                dbc.Textarea(id="client-description",
                                            placeholder="Description du client...",
                                            style={"height": "100px"})
                            ], md=6),

                     
                        dbc.Col([
                                    dbc.Label("Appareils à associer", className="mb-2"),
                                    html.Div(
                                        id="device-checklist-container",
                                        style={
                                            "border": "1px solid #dee2e6",
                                            "borderRadius": "5px",
                                            "padding": "10px",
                                            "minHeight": "200px",
                                            "maxHeight": "300px",
                                            "overflowY": "auto"
                                        },
                                        children=[
                                            dcc.Checklist(
                                                id="device-checklist",
                                                options=[],  # Tu rempliras ça dynamiquement
                                                value=[],
                                                labelStyle={"display": "block"}
                                            )
                                        ]
                                    ),
                                    dbc.FormText("Sélectionnez les appareils sans client à associer")
                                ], md=6)
                                ], className="mb-3"),

                        dbc.Button("Créer le client", id="submit-client", color="primary", className="me-2"),
                        html.Div(id="client-add-output", className="mt-3")
                    ])
                ])
            ])
        ])


# Callback corrigé pour charger les appareils
@callback(
    Output("device-checklist-container", "children"),
    Input("tabs-clients", "value"),
    Input("refresh-devices-interval", "n_intervals"),
    Input("refresh-device-checklist-flag", "data")  
)
def update_device_checklist(tab, n_intervals, refresh_flag):
    if tab != "add":
        raise PreventUpdate

    try:
        conn = create_connection()
        if not conn:
            raise Exception("Connexion PostgreSQL échouée")

        with conn.cursor() as cursor:
            devices = get_devices_without_client(cursor)
        conn.close()

        print(f"🔍 {len(devices)} appareils sans client trouvés")

        if not devices:
            return html.Div(
                "✅ Tous les appareils sont associés à un client",
                className="text-success text-center p-3"
            )

        return dbc.Checklist(
            id="device-checklist",
            options=[{"label": dev, "value": dev} for dev in devices],
            switch=True,
            className="device-checkboxes",
            style={
                "display": "flex",
                "flexDirection": "column",
                "gap": "8px"
            }
        )

    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return dbc.Alert(
            f"Erreur de chargement des appareils: {str(e)}",
            color="danger",
            className="p-3"
        )
    

    

@callback(
    Output("client-add-output", "children"),
    Output("client-name", "value", allow_duplicate=True),
    Output("client-description", "value", allow_duplicate=True),
    Output("device-checklist", "value", allow_duplicate=True),
    Output("refresh-devices-interval", "n_intervals", allow_duplicate=True),
    Output("hide-alert-interval", "disabled"),
    Input("submit-client", "n_clicks"),
    State("client-name", "value"),
    State("client-description", "value"),
    State("device-checklist", "value"),
    prevent_initial_call=True
)


def create_new_client(n_clicks, client_name, client_description, selected_devices):
    print("📥 Callback create_new_client déclenché")
    print(f"Nom reçu : {client_name}")
    print(f"Description : {client_description}")
    print(f"Devices sélectionnés : {selected_devices}")

    if not client_name:
        return (
            dbc.Alert("⚠️ Le nom du client est requis.", color="warning", className="mt-3"),
            no_update, no_update, no_update, no_update, no_update
        )

    if not selected_devices:
        return (
            dbc.Alert("⚠️ Vous devez sélectionner au moins un appareil.", color="warning", className="mt-3"),
            no_update, no_update, no_update, no_update, no_update
        )


    conn = None
    try:
        conn = create_connection()
        if not conn:
            raise Exception("Connexion PostgreSQL échouée")

        with conn.cursor() as cursor:
            add_client(client_name, client_description, cursor)
            print("✅ Client inséré")

            if selected_devices:
                for device in selected_devices:
                    print(f"🔗 Appareil associé : {device}")
                    save_device_to_client(device, client_name, cursor)

        conn.commit()
        conn.close()

        # 🆕 Nouvelle connexion pour mettre à jour la liste du dropdown
        conn2 = create_connection()
        client_options = []
        if conn2:
            with conn2.cursor() as cursor2:
                cursor2.execute("SELECT name FROM clients ORDER BY name")
                clients = cursor2.fetchall()
                client_options = [{"label": c[0], "value": c[0]} for c in clients]
            conn2.close()

        return (
            dbc.Alert(" Client ajouté avec succès", color="success"),
            "", "", [], 0,
             False
        )

    except Exception as e:
        print(f"Erreur lors de la création du client : {str(e)}")
        if conn:
            try:
                conn.rollback()
                conn.close()
            except Exception as rollback_err:
                print(f"❗ Erreur pendant rollback : {rollback_err}")
        return (
            dbc.Alert(f"❌ Erreur : {str(e)}", color="danger"),
            client_name,
            client_description,
            selected_devices,
            no_update,
            no_update,
             False 
        )

@callback(
    Output("delete-client-output", "children"),
    Output("hide-delete-alert-interval", "disabled"),
    Output("refresh-device-checklist-flag", "data"),  # 👈 NEW
    Input("delete-client-btn", "n_clicks"),
    State("delete-client-dd", "value"),
    prevent_initial_call=True
)
def delete_client_from_add_tab(n_clicks, selected_client):
    if not selected_client:
        return dbc.Alert("⚠️ Veuillez sélectionner un client à supprimer.", color="warning"), False, no_update

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            delete_client_and_unassign_devices(selected_client, cursor)
        conn.commit()
        conn.close()
        return (
            dbc.Alert(f"✅ Client '{selected_client}' supprimé et appareils dissociés.", color="success"),
            False,
            True  # 👈 Déclenche le refresh
        )
    except Exception as e:
        return (
            dbc.Alert(f"❌ Erreur : {str(e)}", color="danger"),
            False,
            no_update
        )

@callback(
    Output("client-add-output", "children", allow_duplicate=True),  # Ajout ici
    Input("hide-alert-interval", "n_intervals"),
    prevent_initial_call=True
)
def hide_alert(n):
    return ""


@callback(
    Output("delete-client-output", "children", allow_duplicate=True),  # Ajout ici
    Input("hide-delete-alert-interval", "n_intervals"),
    prevent_initial_call=True
)
def hide_delete_alert(n):
    return ""
@callback(
    Output("client-options-store", "data"),
    Input("submit-client", "n_clicks"),
    Input("delete-client-btn", "n_clicks"),
    Input("tabs-clients", "value"), 
    prevent_initial_call=False,
    allow_missing=True 
)
def update_client_options(n1, n2, tab):
    if tab != "add": 
        raise PreventUpdate

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT DISTINCT client FROM (
                    SELECT name AS client FROM clients
                    UNION
                    SELECT client FROM devices
                ) AS all_clients
                WHERE client IS NOT NULL AND client != 'none'
                ORDER BY client
            """)
            clients = cursor.fetchall()
            return [{"label": c[0], "value": c[0]} for c in clients]
    except Exception as e:
        print("❌ Erreur mise à jour client-options-store:", e)
        return []
@callback(
    Output("delete-client-dd", "options"),
    Input("client-options-store", "data")
)
def update_dropdown_options(client_options):
    return client_options if client_options else []


#_______________________________________callback of client part _________________________#
@callback(
    Output("client-dd", "options"),
    Input("tabs-clients", "value"),
    prevent_initial_call=False
)
def update_client_dropdown(tab):
    if tab != "client":
        raise PreventUpdate

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT DISTINCT name FROM clients ORDER BY name")
            clients = cursor.fetchall()
            return [{"label": c[0], "value": c[0]} for c in clients]
    except Exception as e:
        print("❌ Erreur update_client_dropdown :", e)
        return []

@callback(
    Output("total-clients", "children"),
    Output("total-devices", "children"),
    Output("devices-without-client", "children"),
    Input("tabs-clients", "value"),
    prevent_initial_call=False
)
def update_global_kpis(tab):
    if tab != "resume":
        raise PreventUpdate

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM clients")
            total_clients = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM devices")
            total_devices = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM devices WHERE client IS NULL OR client = 'none'")
            devices_without_client = cursor.fetchone()[0]

        return str(total_clients), str(total_devices), str(devices_without_client)

    except Exception as e:
        print("❌ Erreur update_global_kpis :", e)
        return "-", "-", "-"


@callback(
    Output("client-device-graph", "figure"),
    Input("tabs-clients", "value")
)
def update_client_device_graph(tab):
    if tab != "resume":
        raise PreventUpdate

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            data = get_device_counts_by_client(cursor)
        conn.close()

        if not data:
            return go.Figure()

        clients = [row[0] for row in data]
        counts = [row[1] for row in data]

        fig = go.Figure(go.Bar(
            x=counts,
            y=clients,
            orientation='h',
            marker=dict(color='#117092'),
            hovertemplate='%{y} : %{x} appareils<extra></extra>'
        ))

        fig.update_layout(
            title="Nombre de devices par client",
            xaxis_title="Nombre de devices",
            yaxis_title="Client",
            yaxis=dict(autorange="reversed"),  # pour le plus grand en haut
            template="plotly_white",
            margin=dict(l=100, r=30, t=40, b=40)
        )

        return fig

    except Exception as e:
        print("Erreur dans update_client_device_graph :", e)
        return go.Figure()

@callback(
    Output("client-info-output", "children"),
    Input("client-dd", "value"),
    prevent_initial_call=True
)
def display_selected_client_info(client_name):
    if not client_name:
        return ""

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            # Description
            cursor.execute("SELECT description FROM clients WHERE name = %s", (client_name,))
            row = cursor.fetchone()
            description = row[0] if row else "Aucune description"

            # Devices et gateways
            cursor.execute("SELECT device, gateway FROM devices WHERE client = %s", (client_name,))
            rows = cursor.fetchall()
            devices = [(dev, gw) for dev, gw in rows]

        # Gateways uniques
        gateways = sorted(set(gw for _, gw in devices if gw and gw != "none"))

        # Protocoles via InfluxDB
        protocols = get_protocols_by_client(client_name)

        cards = [
            dbc.Card([
                dbc.CardHeader("🧾 Nom du client"),
                dbc.CardBody(html.H5(client_name))
            ], className="mb-3"),

            dbc.Card([
                dbc.CardHeader("🗒️ Description"),
                dbc.CardBody(html.P(description or "Pas de description disponible."))
            ], className="mb-3"),

            dbc.Card([
                dbc.CardHeader("📡 Protocoles utilisés"),
                dbc.CardBody(
                    html.Ul([html.Li(proto) for proto in protocols])
                    if protocols else html.P("Aucun protocole trouvé.")
                )
            ], className="mb-3"),

            dbc.Card([
                dbc.CardHeader("📶 Gateways associées"),
                dbc.CardBody(
                    html.Ul([html.Li(gw) for gw in gateways])
                    if gateways else html.P("Aucune gateway trouvée.")
                )
            ], className="mb-3"),

            dbc.Card([
                dbc.CardHeader("📟 Appareils associés"),
                dbc.CardBody(
                    html.Ul([
                        html.Li(f"{dev} — Gateway : {gw}")
                        for dev, gw in devices
                    ]) if devices else html.P("Aucun appareil associé.")
                )
            ], className="mb-3"),
        ]

        return cards

    except Exception as e:
        print("❌ Erreur display_selected_client_info:", e)
        return dbc.Alert(f"Erreur : {e}", color="danger")
   

@callback(
    Output("global-device-status-pie", "figure"),
    Input("tabs-clients", "value"),
    prevent_initial_call=False
)
def update_global_state_pie(tab):
    if tab != "resume":
        raise PreventUpdate

    try:
        from utils import get_all_devices, get_device_trames, state

        devices = get_all_devices()

        if not devices:
            return go.Figure()

        state_counts = {
            "🟢 Actif": 0,
            "🟠 En retard": 0,
            "🔴 Inactif": 0,
            "❓ Inconnu": 0,
        }

        for device in devices:
            df_last = get_device_trames(device)
            status, *_ = state(df_last)
            if status in state_counts:
                state_counts[status] += 1
            else:
                state_counts["❓ Inconnu"] += 1

        # ✅ Couleurs fixes
        color_map = {
            "🟢 Actif": "#28a745",
            "🟠 En retard": "#ffc107",
            "🔴 Inactif": "#dc3545",
            "❓ Inconnu": "#6c757d"
        }

        labels, values, pulls, colors = [], [], [], []
        for key, val in state_counts.items():
            if val > 0:
                labels.append(key)
                values.append(val)
                pulls.append(0.1 if key == "🔴 Inactif" else 0)
                colors.append(color_map.get(key, "#FAF6F6"))

        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            pull=pulls,
            hole=0.3,
            marker=dict(colors=colors)
        )])

        fig.update_layout(
            title=f"État global de {len(devices)} appareils",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=40, b=10, l=20, r=20)
        )

        return fig

    except Exception as e:
        print("❌ Erreur update_global_state_pie :", e)
        return go.Figure()




@callback(
    Output("client-pie-chart-container", "children"),
    Input("client-dd", "value"),
    State("theme-store", "data"),
    prevent_initial_call=True
)
def update_client_state_pie(client_name, theme):
    if not client_name:
        return ""

    try:
        conn = create_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT device FROM devices WHERE client = %s", (client_name,))
            devices = [row[0] for row in cursor.fetchall()]
        conn.close()

        if not devices:
            return dbc.Alert("Aucun appareil associé à ce client.", color="info")


        state_counts = {
            "🟢 Actif": 0,
            "🟠 En retard": 0,
            "🔴 Inactif": 0,
            "❓ Inconnu": 0,
        }

        for device in devices:
            df_last = get_device_trames(device)
            status, *_ = state(df_last)
            if status in state_counts:
                state_counts[status] += 1
            else:
                state_counts["❓ Inconnu"] += 1

        # 🎨 Couleurs selon thème
        color_map = {
            "light": {
                "🟢 Actif": "#28a745",
                "🟠 En retard": "#ffc107",
                "🔴 Inactif": "#dc3545",
                "❓ Inconnu": "#6c757d"
            },
            "dark": {
                "🟢 Actif": "#90ee90",
                "🟠 En retard": "#ffd580",
                "🔴 Inactif": "#ff6b6b",
                "❓ Inconnu": "#999999"
            }
        }.get(theme, {})

        labels, values, pulls, colors = [], [], [], []
        for key, val in state_counts.items():
            if val > 0:
                labels.append(key)
                values.append(val)
                pulls.append(0.1 if key == "🔴 Inactif" else 0)
                colors.append(color_map.get(key, "white"))

        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            pull=pulls,
            hole=0.3,
            marker=dict(colors=colors)
        )])

        fig.update_layout(
            title=f"État des {len(devices)} appareils de {client_name}",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=40, b=10, l=20, r=20)
        )

        return dbc.Card([
            dbc.CardBody(dcc.Graph(figure=fig))
        ], className="mb-4 shadow")

    except Exception as e:
        print("❌ Erreur update_client_state_pie :", e)
        return dbc.Alert(f"Erreur : {e}", color="danger")
