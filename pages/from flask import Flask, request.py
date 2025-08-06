from flask import Flask, request
from influxdb_client import InfluxDBClient, Point, WriteOptions
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime
import json
from json import dumps
from devices import process_device
# --- Configuration InfluxDB ---
INFLUX_URL = "http://influxdb:8086"
INFLUX_TOKEN = "JJX5EQJcmcuwWz95H5fel0ySiM2OSZi5H4z7NV_kcLZukaurZuJAVgot-Y8juRR-x-gZq94fS2HhRYuAetmbDg=="
INFLUX_ORG = "free"
INFLUX_BUCKET = "freeiot"

# --- Initialisation InfluxDB ---
client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = client.write_api(write_options=SYNCHRONOUS)

# --- Initialisation Flask ---
app = Flask(__name__)

# --- Endpoint POST ---
@app.route('/uplink', methods=['POST'])
def uplink():
    print("Requete reçue sur /uplink")
    data = request.get_json()
    print("Donnees JSON reçues :\n", dumps(data, indent=2, ensure_ascii=False))
    success, message = process_device(data, write_api, INFLUX_BUCKET, INFLUX_ORG)
    if success:
        return "OK", 200
    else:
        print(message, flush=True)
        return message, 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
/////// device.Py
  GNU nano 7.2                                                                           devices.py                                                                                    from datetime import datetime
from influxdb_client import Point
last_received_time = {}
def process_device(data, write_api, bucket, org):

    try:
        device = data["device"]
        protocol = data.get("protocol", "unknown")
        ts = data.get("timestamp", int(datetime.utcnow().timestamp()))
        metadata = data.get("metadata", {})
        freq = metadata.get("freq", None)

        previous_ts = last_received_time.get(device)
        if previous_ts is not None and freq is not None:
            elapsed = ts - previous_ts
        last_received_time[device] = ts
        # Création du point Influx
        point = (
            Point("trame_recue")
            .tag("device", device)
            .tag("protocol", protocol)
            .field("received", 1)
            .time(datetime.utcfromtimestamp(ts))
        )
        if freq is not None:
            point = point.field("freq", float(freq))
        for field in ["rssi", "snr", "SF", "fport", "FCntUp", "FCntDown"]:
            val = metadata.get(field, None)
            if isinstance(val, (int, float)):
              point = point.field(field, float(val))
        print(" Données insérées pour", device)
        print(" metadata =", metadata)
        write_api.write(bucket=bucket, org=org, record=point)
        return True, "Trame enregistrée"


    except:
        return False, " Trame invalide"





