import imaplib
import email
from email.header import decode_header
import os
import openai
import requests

# ===============================
# 🔧 CONFIGURACIÓN PRINCIPAL
# ===============================

# Tu correo y contraseña de aplicación de Gmail
EMAIL_USER = "daniel.ramirez7496@alumnos.udg.mx"
EMAIL_PASS = "xxte rjim fztx xgoi"

# Tu API key de OpenAI
openai.api_key = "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"

# Configuración del bot de Telegram
TELEGRAM_TOKEN = "8544326622:AAG52Ilt3d-fZzRVj_Dk_OerP7P_wOcd7Tc"
CHAT_ID = "6974492964"

# Carpeta donde se guardarán los correos clasificados
CARPETA_BASE = "Correos_Clasificados"

# ===============================
# 📬 FUNCIONES PRINCIPALES
# ===============================

def conectar_gmail():
    """Conecta a Gmail mediante IMAP."""
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select("inbox")
        print("✅ Conexión exitosa a Gmail.")
        return mail
    except Exception as e:
        print(f"❌ Error al conectar con Gmail: {e}")
        return None


def obtener_correos(mail, n=5):
    """Obtiene los últimos n correos del buzón."""
    correos = []
    try:
        status, mensajes = mail.search(None, "ALL")
        if status != "OK":
            print("⚠️ No se pudo acceder a los correos.")
            return correos

        mensajes = mensajes[0].split()
        for num in mensajes[-n:]:
            status, data = mail.fetch(num, "(RFC822)")
            if status != "OK":
                continue

            msg = email.message_from_bytes(data[0][1])

            # Decodificar asunto con manejo de errores
            asunto, encoding = decode_header(msg["Subject"])[0]
            if isinstance(asunto, bytes):
                try:
                    asunto = asunto.decode(encoding or "utf-8", errors="replace")
                except:
                    asunto = asunto.decode("latin-1", errors="replace")

            remitente = msg.get("From")
            cuerpo = ""

            if msg.is_multipart():
                for parte in msg.walk():
                    tipo = parte.get_content_type()
                    dispo = str(parte.get("Content-Disposition"))
                    if tipo == "text/plain" and "attachment" not in dispo:
                        cuerpo = parte.get_payload(decode=True).decode(errors="ignore")
                        break
            else:
                cuerpo = msg.get_payload(decode=True).decode(errors="ignore")

            correos.append({"asunto": asunto, "remitente": remitente, "cuerpo": cuerpo})
    except Exception as e:
        print(f"❌ Error al obtener correos: {e}")
    return correos


def clasificar_correo(asunto, cuerpo):
    """Usa OpenAI GPT para clasificar el correo en una categoría."""
    prompt = f"""
    Clasifica el siguiente correo en una de las categorías:
    - Trabajo
    - Universidad
    - Promociones
    - Personal
    - Otros

    Asunto: {asunto}
    Cuerpo: {cuerpo[:300]}

    Devuelve solo el nombre de la categoría.
    """
    try:
        respuesta = openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
        )
        categoria = respuesta.choices[0].message.content.strip()
        return categoria
    except Exception as e:
        print(f"❌ Error en clasificación: {e}")
        return "Otros"


def guardar_correo(correo, categoria):
    """Guarda el correo en una carpeta según su categoría."""
    carpeta = os.path.join(CARPETA_BASE, categoria)
    os.makedirs(carpeta, exist_ok=True)

    nombre_archivo = f"{correo['asunto'][:50].replace('/', '-')}.txt"
    ruta = os.path.join(carpeta, nombre_archivo)

    with open(ruta, "w", encoding="utf-8") as f:
        f.write(f"Remitente: {correo['remitente']}\n")
        f.write(f"Asunto: {correo['asunto']}\n\n")
        f.write(correo["cuerpo"])

    print(f"📁 Guardado en {carpeta}")


def enviar_notificacion(mensaje):
    """Envía un mensaje de Telegram con manejo de errores."""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        data = {"chat_id": CHAT_ID, "text": mensaje}
        r = requests.post(url, data=data)
        if r.status_code == 200:
            print("✅ Notificación enviada por Telegram.")
        else:
            print(f"⚠️ Error al enviar notificación: {r.status_code} -> {r.text}")
    except Exception as e:
        print(f"❌ No se pudo conectar a Telegram: {e}")


# ===============================
# 🚀 FLUJO PRINCIPAL
# ===============================

def main():
    mail = conectar_gmail()
    if not mail:
        enviar_notificacion("❌ Error: No se pudo conectar a Gmail.")
        return

    correos = obtener_correos(mail)
    if not correos:
        print("📭 No hay correos nuevos.")
        enviar_notificacion("📭 No hay correos nuevos para clasificar.")
        return

    print(f"📨 Se obtuvieron {len(correos)} correos.")

    for correo in correos:
        categoria = clasificar_correo(correo["asunto"], correo["cuerpo"])
        guardar_correo(correo, categoria)

    enviar_notificacion(f"📬 Se clasificaron {len(correos)} correos correctamente.")

    mail.logout()


if __name__ == "__main__":
    main()
