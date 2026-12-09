import socket
import time
import urllib.request
import json

# ================= CONFIGURACIÓN =================
CALLSIGN = "LU2HNC-13"
PASSCODE = "17340"
LATITUD = -31.0232
LONGITUD = -64.0601
CIUDAD = "Colonia+Caroya,Argentina"
COMENTARIO = "Estacion WX Virtual - Colonia Caroya"
INTERVALO_MINUTOS = 10
# =================================================

def decimal_a_aprs_lat(lat):
    hemi = "N" if lat >= 0 else "S"
    lat = abs(lat)
    grados = int(lat)
    minutos = (lat - grados) * 60
    return f"{grados:02d}{minutos:05.2f}{hemi}"

def decimal_a_aprs_lon(lon):
    hemi = "E" if lon >= 0 else "W"
    lon = abs(lon)
    grados = int(lon)
    minutos = (lon - grados) * 60
    return f"{grados:03d}{minutos:05.2f}{hemi}"

def obtener_clima():
    url = "https://" + "wttr.in/" + CIUDAD + "?format=j1"
    peticion = urllib.request.Request(url, headers={"User-Agent": "curl/7.81.0"})
    with urllib.request.urlopen(peticion, timeout=20) as resp:
        texto = resp.read().decode("utf-8")
        datos = json.loads(texto)["current_condition"][0]

    temp_f = int(round(float(datos["temp_F"])))
    hum = int(round(float(datos["humidity"])))
    if hum >= 100:
        hum = 0
    presion_tenths_mb = int(round(float(datos["pressure"]) * 10))
    viento_dir = int(round(float(datos["winddirDegree"])))
    viento_vel = int(round(float(datos["windspeedMiles"])))
    rafagas = viento_vel
    lluvia_1h = int(round(float(datos["precipInches"]) * 100))

    temp_str = f"{temp_f:03d}" if temp_f >= 0 else f"-{abs(temp_f):02d}"

    trama_wx = (
        f"={decimal_a_aprs_lat(LATITUD)}/{decimal_a_aprs_lon(LONGITUD)}_"
        f"{viento_dir:03d}/{viento_vel:03d}g{rafagas:03d}t{temp_str}"
        f"r{lluvia_1h:03d}p...P...h{hum:02d}b{presion_tenths_mb:05d} {COMENTARIO}"
    )
    return trama_wx

def enviar_aprs(trama_wx):
    paquete = f"{CALLSIGN}>APRS,TCPIP*:{trama_wx}\r\n"
    login = f"user {CALLSIGN} pass {PASSCODE} vers PythonWX 1.0\r\n"

    with socket.create_connection(("rotate.aprs2.net", 14580), timeout=15) as s:
        s.recv(1024)
        s.sendall(login.encode("ascii"))
        resp = s.recv(1024).decode("ascii", errors="ignore")
        if "verified" not in resp.lower():
            print("ATENCIÓN: Respuesta del servidor:", resp.strip())
        time.sleep(1)
        s.sendall(paquete.encode("ascii"))
        print(f"[{time.strftime('%H:%M:%S')}] Enviado con éxito: {paquete.strip()}")

if __name__ == "__main__":
    print(f"Iniciando estación meteorológica APRS para {CALLSIGN}...")
    while True:
        try:
            trama = obtener_clima()
            enviar_aprs(trama)
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Error: {e}")
        time.sleep(INTERVALO_MINUTOS * 60)
