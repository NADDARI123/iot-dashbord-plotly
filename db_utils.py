import psycopg2
from psycopg2 import OperationalError
import time

# Configuration PostgreSQL
POSTGRES_CONFIG = {
    "host": "postgres",
    "port": 5432,
    "database": "chirpstack",
    "user": "chirpstack",
    "password": "chirpstack"
}

print("Initialisation de db_utils.py")

def create_connection():
    try:
        conn = psycopg2.connect(**POSTGRES_CONFIG)
        conn.autocommit = False
        print(f"✅ Connexion PostgreSQL établie")
        return conn
    except OperationalError as e:
        print(f"❌ Erreur de connexion PostgreSQL: {e}")
        return None


def create_tables_if_not_exist(conn):
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) UNIQUE NOT NULL,
                    description TEXT
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS devices (
                    device VARCHAR(255) PRIMARY KEY,
                    client VARCHAR(255),
                    gateway VARCHAR(255),
                    last_seen TIMESTAMP
                );
            """)
        conn.commit()
        print("✅ Tables 'clients' et 'devices' vérifiées/créées.")
    except Exception as e:
        print(f"❌ Erreur création tables: {e}")




# Fonction manquante

def save_metadata_to_postgres(device, client, gateway, cursor, conn):
    try:
        # On récupère le client actuel
        cursor.execute("SELECT client FROM devices WHERE device = %s", (device,))
        row = cursor.fetchone()
        client_already_set = row and row[0] and row[0] != "none"

        if client_already_set:
            # Ne pas écraser le client existant
            cursor.execute("""
                INSERT INTO devices (device, client, gateway, last_seen)
                VALUES (%s, %s, %s, NOW())
                ON CONFLICT (device)
                DO UPDATE SET
                    gateway = EXCLUDED.gateway,
                    last_seen = NOW()
            """, (device, row[0], gateway))  # on garde le client existant
        else:
            # Aucun client défini, on peut le définir maintenant
            cursor.execute("""
                INSERT INTO devices (device, client, gateway, last_seen)
                VALUES (%s, %s, %s, NOW())
                ON CONFLICT (device)
                DO UPDATE SET
                    client = EXCLUDED.client,
                    gateway = EXCLUDED.gateway,
                    last_seen = NOW()
            """, (device, client, gateway))

        conn.commit()
        print(f"✅ Métadonnées sauvegardées pour {device}")

    except Exception as e:
          conn.rollback()  # 🔄 Ajoute ceci pour annuler la transaction si erreur
          print(f"❌ Erreur sauvegarde métadonnées: {e}")
          raise


# 🔍 Devices sans client
def get_devices_without_client(cursor):
    try:
        cursor.execute("SELECT device FROM devices WHERE client = 'none' OR client IS NULL")
        return [row[0] for row in cursor.fetchall()]
    except Exception as e:
        print(f"❌ Erreur récupération appareils: {e}")
        return []

# ➕ Ajouter un client
def add_client(name, description, cursor):
    try:
        cursor.execute("""
            INSERT INTO clients (name, description)
            VALUES (%s, %s)
            ON CONFLICT (name)
            DO UPDATE SET description = EXCLUDED.description
        """, (name, description))
    except Exception as e:
        print(f"❌ Erreur ajout client: {e}")
# 💾 Associer un device à un client

def save_device_to_client(device, client, cursor):
    try:
        cursor.execute("""
            UPDATE devices SET client = %s WHERE device = %s
        """, (client, device))
    except Exception as e:
        print(f"❌ Erreur assignation device/client: {e}")

 

def get_all_clients(cursor):
    try:
        cursor.execute("""
            SELECT DISTINCT client FROM (
                SELECT name AS client FROM clients
                UNION
                SELECT client FROM devices
            ) AS all_clients
            WHERE client IS NOT NULL AND client != 'none'
            ORDER BY client
        """)
        return [row[0] for row in cursor.fetchall()]
    except Exception as e:
        print(f"❌ Erreur récupération clients: {e}")
        return []
def ensure_client_exists_in_clients_table(client_name, cursor):
    cursor.execute("SELECT COUNT(*) FROM clients WHERE name = %s", (client_name,))
    exists = cursor.fetchone()[0] > 0
    if not exists:
        cursor.execute(
            "INSERT INTO clients (name, description) VALUES (%s, %s)",
            (client_name, "Ajout automatique depuis devices")
        )

def update_device_client(device, new_client, cursor):
    cursor.execute(
        "UPDATE devices SET client = %s WHERE device = %s",
        (new_client, device)
    )

# 🔥 Supprimer un client et réinitialiser ses devices
def delete_client_and_unassign_devices(client_name, cursor):
    try:
        cursor.execute("UPDATE devices SET client = 'none' WHERE client = %s", (client_name,))
        cursor.execute("DELETE FROM clients WHERE name = %s", (client_name,))
    except Exception as e:
        print(f"❌ Erreur suppression client: {e}")
        raise
def get_device_counts_by_client(cursor):
    cursor.execute("""
        SELECT client, COUNT(*) AS nb_devices
        FROM devices
        WHERE client IS NOT NULL AND client != 'none'
        GROUP BY client
        ORDER BY nb_devices DESC
    """)
    return cursor.fetchall()  # [("kawther", 6), ("naddari", 4), ...]
