import imaplib
import email
from email.header import decode_header
import openai
import os
import requests  

# ===================== CONFIGURACIÓN =====================
# Credenciales de Gmail (usa contraseña de aplicación)
EMAIL_USER = "daniel.ramirez7496@alumnos.udg.mx"
EMAIL_PASS = "xxte rjim fztx xgoi"

# API Key de OpenAI
openai.api_key = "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"

# Datos del bot de Telegram
BOT_TOKEN = "8544326622:AAG52Ilt3d-fZzRVj_Dk_OerP7P_wOcd7Tc"
CHAT_ID = "6974492964"

# Carpeta donde se guardarán los correos
CARPETA_SALIDA = "CorreosClasificados"

if not os.path.exists(CARPETA_SALIDA):
    os.makedirs(CARPETA_SALIDA)

# ===================== FUNCIONES =====================

def enviar_mensaje_telegram(texto):
    """Envía una notificación al usuario en Telegram."""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": texto}
    try:
        requests.post(url, data=payload)
        print("📨 Notificación enviada por Telegram.")
    except Exception as e:
        print("❌ Error al enviar mensaje a Telegram:", e)


def obtener_correos():
    """Conecta al buzón de Gmail y obtiene los últimos 10 correos."""
    print("Conectando al servidor de Gmail...")
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(EMAIL_USER, EMAIL_PASS)
    mail.select("inbox")

    status, data = mail.search(None, "ALL")
    correos_ids = data[0].split()[-10:]  # Últimos 10 correos

    lista_correos = []

    for i in correos_ids:
        status, data = mail.fetch(i, "(RFC822)")
        for respuesta in data:
            if isinstance(respuesta, tuple):
                msg = email.message_from_bytes(respuesta[1])
                asunto, encoding = decode_header(msg["Subject"])[0]

                # 🔧 Evita error "unknown-8bit"
                if isinstance(asunto, bytes):
                    try:
                        asunto = asunto.decode(encoding or "utf-8")
                    except (LookupError, AttributeError):
                        asunto = asunto.decode("utf-8", errors="ignore")

                remitente = msg.get("From")

                cuerpo = ""
                if msg.is_multipart():
                    for parte in msg.walk():
                        tipo = parte.get_content_type()
                        disp = str(parte.get("Content-Disposition"))
                        if tipo == "text/plain" and "attachment" not in disp:
                            try:
                                cuerpo += parte.get_payload(decode=True).decode()
                            except:
                                pass
                            break
                else:
                    try:
                        cuerpo = msg.get_payload(decode=True).decode()
                    except:
                        cuerpo = ""

                lista_correos.append({
                    "asunto": asunto,
                    "remitente": remitente,
                    "cuerpo": cuerpo
                })
    mail.logout()
    print(f"Se obtuvieron {len(lista_correos)} correos correctamente.\n")
    return lista_correos


def clasificar_con_openai(texto):
    """Usa ChatGPT para clasificar el correo."""
    prompt = f"""
    Analiza este correo y clasifícalo en una de las siguientes categorías:
    [Urgente, Trabajo, Personal, Promoción, Spam, Otro]
    Responde solo con el nombre de la categoría.

    Contenido del correo:
    {texto}
    """
    try:
        respuesta = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}]
        )
        categoria = respuesta["choices"][0]["message"]["content"].strip()
        return categoria
    except Exception as e:
        print("Error al clasificar con OpenAI:", e)
        return "Error"


def guardar_correo(correo, categoria):
    """Guarda el correo como .txt en su carpeta."""
    carpeta_cat = os.path.join(CARPETA_SALIDA, categoria)
    if not os.path.exists(carpeta_cat):
        os.makedirs(carpeta_cat)

    nombre_archivo = os.path.join(
        carpeta_cat,
        f"{correo['asunto'][:50].replace('/', '_')}.txt"
    )

    with open(nombre_archivo, "w", encoding="utf-8") as f:
        f.write(f"Remitente: {correo['remitente']}\n")
        f.write(f"Asunto: {correo['asunto']}\n\n")
        f.write(correo["cuerpo"])

    print(f"Correo guardado en categoría '{categoria}': {correo['asunto']}")


def main():
    correos = obtener_correos()

    for correo in correos:
        print(f"\nClasificando: {correo['asunto']}")
        categoria = clasificar_con_openai(correo["cuerpo"])
        print(f"→ Categoría asignada: {categoria}")

        guardar_correo(correo, categoria)

        # 🚨 Si es urgente, envía mensaje a Telegram
        if categoria.lower() == "urgente":
            mensaje = f"📧 CORREO URGENTE\nDe: {correo['remitente']}\nAsunto: {correo['asunto']}"
            enviar_mensaje_telegram(mensaje)

    print("\n✅ Clasificación completada y notificaciones enviadas.")


if __name__ == "__main__":
    main()
