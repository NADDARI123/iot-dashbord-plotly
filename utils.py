import pandas as pd
import numpy as np
from influxdb_client import InfluxDBClient, Point
import warnings
from influxdb_client.client.warnings import MissingPivotFunction
warnings.simplefilter("ignore", MissingPivotFunction)
from datetime import datetime, timedelta
import pytz
import dash_bootstrap_components as dbc
from pages.email_utils import check_and_alert
from dash import html
import os
import json
from influxdb_client.client.write_api import SYNCHRONOUS


paris_tz = pytz.timezone("Europe/Paris")  

INFLUX_URL = "http://51.83.79.182:8086"
INFLUX_TOKEN = "JJX5EQJcmcuwWz95H5fel0ySiM2OSZi5H4z7NV_kcLZukaurZuJAVgot-Y8juRR-x-gZq94fS2HhRYuAetmbDg=="
INFLUX_ORG = "free"
INFLUX_BUCKET = "freeiot"

client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)




def get_device_trames(device, selected_date=None):
        if selected_date is None:
            selected_date = datetime.utcnow().date()

        start = paris_tz.localize(datetime.combine(selected_date, datetime.min.time())).astimezone(pytz.utc)
        end = paris_tz.localize(datetime.combine(selected_date, datetime.max.time())).replace(microsecond=0).astimezone(pytz.utc)

        start_str = start.strftime("%Y-%m-%dT%H:%M:%SZ")
        end_str = end.strftime("%Y-%m-%dT%H:%M:%SZ")

        query = f'''
        from(bucket: "{INFLUX_BUCKET}")
        |> range(start: {start_str}, stop: {end_str})
        |> filter(fn: (r) => r._measurement == "trame_recue")
        |> filter(fn: (r) => r.device == "{device}")
        '''

        df = client.query_api().query_data_frame(query)

        if isinstance(df, list):
            df = pd.concat(df, ignore_index=True)

        # Si aucune donnée pour cette journée
        if df.empty:
            return pd.DataFrame()

        # Vérifie la présence de _time comme timestamp
        if "_time" not in df.columns:
            raise KeyError("__time manquant dans le résultat Influx, vérifie la requête Flux")

        # Convertit _time en datetime et renvoie le DataFrame
        df["_time"] = pd.to_datetime(df["_time"])
        return df


def clean_signal_df(df, value_col="_value"):
    df = df.copy()
    # Supprimer les None / NaN / 0.0
    df = df[df[value_col].notna()]
    df = df[df[value_col] != 0.0]

    return df
def get_all_devices():
    query = f'''
    import "influxdata/influxdb/schema"
    schema.tagValues(bucket: "{INFLUX_BUCKET}", tag: "device")
    '''
    result = client.query_api().query(query)
    return sorted([record.get_value() for table in result for record in table.records])

def get_all_protocals():
    query = f'''
    import "influxdata/influxdb/schema"
    schema.tagValues(bucket: "{INFLUX_BUCKET}", tag: "protocol")
    '''
    result = client.query_api().query(query)
    return sorted(set(
        record.get_value() for table in result for record in table.records if record.get_value()
    ))

def get_devices_by_protocol(protocol):
    protocol = protocol.lower()
    query = f'''
    import "influxdata/influxdb/schema"
    schema.tagValues(
        bucket: "{INFLUX_BUCKET}",
        tag: "device",
        predicate: (r) => r["protocol"] == "{protocol}"
    )
    '''
    result = client.query_api().query(query)
    return sorted([record.get_value() for table in result for record in table.records])


def state(df_last):
    if df_last.empty:
        return "❓ Inconnu", None, None, "status-inactive", None

    try:
        df_last["_time"] = pd.to_datetime(df_last["_time"], utc=True).dt.tz_convert(paris_tz)

        last_time = df_last["_time"].max()

        now = pd.Timestamp.now(tz=paris_tz)
        delta = now - last_time
        delta_sec = delta.total_seconds()

    except Exception as e:
        print(f"❌ Erreur dans state() – gestion du temps : {e}")
        return "❓ Erreur temps", None, None, "status-inactive", None

    # Récupération de la fréquence
    latest_freq = None
    try:
        df_freq = df_last[df_last["_field"] == "freq"]
        if not df_freq.empty:
            latest_freq = int(df_freq["_value"].iloc[-1])
    except Exception as e:
        print(f"⚠️ Erreur récupération fréquence : {e}")

    # Détermination du statut
    if latest_freq is not None:
        if delta_sec < latest_freq:
            status = "🟢 Actif"
            card_status_class = "status-active"
        elif delta_sec < 4 * latest_freq: #hedhi na mbdeltha lezm tetsala7 kif nji raja3ha 
            status = "🟠 En retard"
            card_status_class = "status-warning"
        else:
            status = "🔴 Inactif"
            card_status_class = "status-inactive"
    else:
        status = "❓ Fréquence inconnue"
        card_status_class = "status-inactive"

    return status, delta_sec, latest_freq, card_status_class, last_time

def format_duration(seconds):
    minutes, sec = divmod(int(seconds), 60)
    return f"{minutes} min {sec} sec"
# utils.py



alert_status = {}

def generate_alert_boxes(df, device=None, delta_sec=None, latest_freq=None, fcntup=None,
                         rssi=None, snr=None, sf=None, count_by_minute=None):
    alert_boxes = []
    types_seen = set()

    def add_unique_alert(alert_type, content, color="info", subject=None):
        if alert_type not in types_seen:
            alert_boxes.append(
                dbc.Alert(content, color=color, dismissable=True, className="mt-2")
            )
            types_seen.add(alert_type)

    # 📡 RSSI faible
    if rssi is not None and rssi < -110:
        add_unique_alert("low_rssi", f"Signal faible détecté (RSSI = {rssi} dBm)", "danger")

    # 📶 SNR faible
    if snr is not None and snr < -5:
        add_unique_alert("low_snr", f" Faible qualité de signal (SNR = {snr})", "warning")

    # 📶 SF élevé
    if sf is not None and sf > 9:
        add_unique_alert("high_sf", f" Spreading Factor trop élevé (SF = {sf})", "warning")
  
    
# 🔁 Trames multiples par minute
    if count_by_minute is not None and not count_by_minute.empty:
        if "minute" in count_by_minute.columns:
            time_col = "minute"
        elif "_minute" in count_by_minute.columns:
            time_col = "_minute"
        else:
            time_col = None

        if time_col:
            minutes_anormales = count_by_minute[count_by_minute["count"] > 1]
            if not minutes_anormales.empty:
                # ✅ Convertir au fuseau horaire de Paris

                minutes_anormales.loc[:, time_col] = minutes_anormales[time_col].dt.tz_convert(paris_tz)
                times_str = ", ".join(minutes_anormales[time_col].dt.strftime("%H:%M").tolist())
                #alert_message = f"⚠️ Plusieurs trames détectées aux mêmes minutes : {times_str}"
                alert_message = f"Plusieurs trames détectées aux mêmes minutes"
                add_unique_alert("trames_multiples_minute", alert_message, "danger", f"Trames multiples détectées pour {device}")


    # 📈 Incrément FCntUp suspect
    if df is not None and "FCntUp" in df["_field"].values:
        df_fcntup = df[df["_field"] == "FCntUp"].sort_values("_time").copy()
        df_fcntup["FCntUp"] = df_fcntup["_value"]
        df_fcntup["fcntup_increment"] = df_fcntup["FCntUp"].diff()
        fcntup_increment = df_fcntup["fcntup_increment"].iloc[-1] if not df_fcntup.empty else 0

        if fcntup_increment > 1:
            alert_html = f" Alerte FCntUp suspect : incrément +{fcntup_increment}"
            add_unique_alert("fcntup_saut", alert_html, "danger")

    return alert_boxes

def check_all_devices_inactivity():
    all_devices = get_all_devices()
    for device in all_devices:
        df_last = get_device_trames(device, None)
        if df_last.empty:
            continue

        status, delta_sec, latest_freq, _, last_time = state(df_last)
        if status == "🔴 Inactif":
            subject = f"Capteur inactif : {device}"
            minutes_inactif = int(delta_sec / 60) if delta_sec else "?"
            freq_minutes = int(latest_freq / 60) if latest_freq else "?"

            message = f"""
Le capteur '{device}' est inactif depuis {minutes_inactif} minutes.
Fréquence attendue : toutes les {freq_minutes} minutes.
Dernière trame reçue : {last_time.strftime('%Y-%m-%d %H:%M:%S') if last_time else 'Inconnue'}.
            """.strip()

            check_and_alert(
                device=device,
                alert_type="inactive_device",
                condition=True,
                subject=subject,
                message=message
            )
def get_protocols_by_client(client_name):
    query = f'''
    import "influxdata/influxdb/schema"
    schema.tagValues(
        bucket: "{INFLUX_BUCKET}",
        tag: "protocol",
        predicate: (r) => r["client"] == "{client_name}"
    )
    '''
    result = client.query_api().query(query)
    return sorted(set(
        record.get_value() for table in result for record in table.records if record.get_value()
    ))
def get_protocols_by_client(client_name):
    query = f'''
    import "influxdata/influxdb/schema"
    schema.tagValues(
        bucket: "{INFLUX_BUCKET}",
        tag: "protocol",
        predicate: (r) => r["client"] == "{client_name}"
    )
    '''
    result = client.query_api().query(query)
    return sorted(set(
        record.get_value() for table in result for record in table.records if record.get_value()
    ))