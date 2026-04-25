#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import socket
import signal
import time
import threading
import serial

HOST = "0.0.0.0"
PORT = 5001

# Debe coincidir con Serial.begin() del Arduino
BAUD = 9600

# Si cambia, ajusta aquí:
# /dev/ttyACM0, /dev/ttyACM1 o /dev/ttyUSB0
SERIAL_PORT = "/dev/ttyACM0"

_running = True
_lock = threading.Lock()


def handle_sig(*_):
    global _running
    _running = False


def open_serial():
    ser = serial.Serial(SERIAL_PORT, BAUD, timeout=2)
    time.sleep(2.0)  # Arduino UNO se reinicia al abrir el puerto
    ser.reset_input_buffer()
    ser.reset_output_buffer()
    print(f"[SERIAL] Conectado a {SERIAL_PORT} @ {BAUD}")
    return ser


def read_line(ser):
    return ser.readline().decode("utf-8", errors="ignore").strip()


def send_to_arduino(ser, cmd):
    # Manda el comando al Arduino
    ser.write((cmd.strip() + "\n").encode("utf-8"))
    ser.flush()

    # Lee una respuesta del Arduino
    resp = read_line(ser)

    if resp:
        return resp
    else:
        return "OK comando enviado, sin respuesta inmediata"


def normalizar_comando(msg):
    msg = msg.strip().upper()

    # Acepta comandos directos
    if msg in ["0", "1", "2", "R"]:
        return msg

    # Acepta palabras desde la página web
    if msg in ["PARAR", "STOP", "DETENER"]:
        return "0"

    if msg in ["DERECHA", "ADELANTE", "LADO1", "GIRO1"]:
        return "1"

    if msg in ["IZQUIERDA", "ATRAS", "LADO2", "GIRO2"]:
        return "2"

    if msg in ["RESET", "REINICIAR", "REINICIAR_VUELTAS"]:
        return "R"

    return None


def main():
    global _running

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    ser = open_serial()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(5)
        s.settimeout(0.5)

        print(f"[TCP] Escuchando en {HOST}:{PORT}")

        while _running:
            try:
                conn, addr = s.accept()
            except socket.timeout:
                continue

            with conn:
                conn.settimeout(1.0)
                data = b""

                try:
                    while True:
                        chunk = conn.recv(1024)
                        if not chunk:
                            break
                        data += chunk
                        if b"\n" in data:
                            break
                except socket.timeout:
                    pass

                msg = data.decode("utf-8", errors="ignore").strip()

                if not msg:
                    conn.sendall(b"ERR comando vacio\n")
                    continue

                cmd = normalizar_comando(msg)

                if cmd is None:
                    conn.sendall(b"ERR comando no valido. Usa 1, 0, 2 o R\n")
                    continue

                try:
                    with _lock:
                        resp = send_to_arduino(ser, cmd)

                    conn.sendall((resp + "\n").encode("utf-8"))

                except Exception as e:
                    conn.sendall((f"ERR {e}\n").encode("utf-8"))

    try:
        ser.close()
    except Exception:
        pass

    print("Cerrado limpio.")


if __name__ == "__main__":
    main()
