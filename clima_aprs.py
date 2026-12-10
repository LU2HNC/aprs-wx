import socket
import time
import urllib.request
import json

# ================= CONFIGURACIÓN =================
CALLSIGN = "LU2HNC-13"
PASSCODE = "17340"
LATITUD = -31.0230
LONGITUD = -64.0601
CIUDAD = "Colonia+Caroya,Argentina"
COMENTARIO = "Estacion WX Virtual - Colonia Caroya"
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

def clima_open_meteo():
    url = (
        "https://api." + "https://open-meteo.com?"
        f"latitude={LATITUD}&longitude={LONGITUD}"
        "&current=temperature_2m,relative_humidity_2m,surface_pressure,wind_speed_10m,wind_direction_10m,wind_gusts_10m,precipitation"
        "&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "PythonWX-APRS/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        datos = json.loads(resp.read().decode("utf-8"))["current"]

    return (
        int(round(datos["temperature_2m"])),
        int(round(datos["relative_humidity_2m"])),
        int(round(datos["surface_pressure"] * 10)),
        int(round(datos["wind_direction_10m"])),
        int(round(datos["wind_speed_10m"])),
        int(round(datos["wind_gusts_10m"])),
        int(round(datos["precipitation"] * 100)),
    )

def clima_wttr():
    url = "https://" + "wttr.in/" + CIUDAD + "?format=j1"
    req = urllib.request.Request(url, headers={"User-Agent": "curl/7.81.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        datos = json.loads(resp.read().decode("utf-8"))["current_condition"][0]

    vel = int(round(float(datos["windspeedMiles"])))
    return (
        int(round(float(datos["temp_F"]))),
        int(round(float(datos["humidity"]))),
        int(round(float(datos["pressure"]) * 10)),
        int(round(float(datos["winddirDegree"]))),
        vel,
        vel,
        int(round(float(datos["precipInches"]) * 100)),
    )

def construir_trama():
    try:
        temp_f, hum, pres, v_dir, v_vel, raf, lluvia = clima_open_meteo()
    except Exception:
        temp_f, hum, pres, v_dir, v_vel, raf, lluvia = clima_wttr()

    if hum >= 100:
        hum = 0
    temp_str = f"{temp_f:03d}" if temp_f >= 0 else f"-{abs(temp_f):02d}"

    return (
        f"={decimal_a_aprs_lat(LATITUD)}/{decimal_a_aprs_lon(LONGITUD)}_"
        f"{v_dir:03d}/{v_vel:03d}g{raf:03d}t{temp_str}"
        f"r{lluvia:03d}p...P...h{hum:02d}b{pres:05d} {COMENTARIO}"
    )

def enviar_aprs(trama_wx):
    paquete = f"{CALLSIGN}>APRS,TCPIP*:{trama_wx}\r\n"
    login = f"user {CALLSIGN} pass {PASSCODE} vers PythonWX 1.0\r\n"

    with socket.create_connection(("rotate.aprs2.net", 14580), timeout=15) as s:
        s.recv(1024)
        s.sendall(login.encode("ascii"))
        s.recv(1024)
        time.sleep(1)
        s.sendall(paquete.encode("ascii"))
        print(f"Enviado con éxito: {paquete.strip()}")

if __name__ == "__main__":
    trama = construir_trama()
    enviar_aprs(trama)

