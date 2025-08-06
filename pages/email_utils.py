import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from datetime import datetime, timedelta
# Pour éviter les mails répétés
alert_status = {}

def send_alert_email(to_email, subject, message_body):
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    from_email = "kawthernaddari1@gmail.com"
    password = "hivl psao zafg kioe"  # App password

    msg = MIMEText(message_body)
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(from_email, password)
            server.send_message(msg)
            print("📧 Email envoyé à", to_email)
    except Exception as e:
        print("❌ Email Erreur  :", e)

def check_and_alert(device, alert_type, condition, subject, message):
    now = datetime.now()
    cooldown = timedelta(minutes=5)  # ✅ délai entre deux emails pour le même problème

    if device not in alert_status:
        alert_status[device] = {}

    last_alert_time = alert_status[device].get(alert_type)

    if condition:
        if not last_alert_time or (now - last_alert_time > cooldown):
            send_alert_email("kaouthar.naddari@gmail.com", subject, message)
            alert_status[device][alert_type] = now  # ✅ on enregistre la date du dernier envoi
        else:
            print(f"⏳ Alerte '{alert_type}' pour '{device}' ignorée (déjà envoyée récemment).")
    else:
        alert_status[device][alert_type] = None  # 🔄 reset si condition résolue
