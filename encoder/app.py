#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.security import check_password_hash
import socket

# ====== CREDENCIALES ======
APP_USER = "inge"
APP_PW_HASH = "scrypt:32768:8:1$21PXwRN60z3ARFZc$3e56562499e2c4fa91c035afb615d9d7d9fb4165bbf2760762fb4f8a23fced0b4b3b2d9e190f448deb178703fc3f737e156026e877b67a4c5e41bb630236c553"
SECRET_KEY = "REDES"

# ====== TCP hacia servidor_tcp.py ======
TCP_HOST = "127.0.0.1"
TCP_PORT = 5001

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static"
)

app.secret_key = SECRET_KEY


def is_logged_in():
    return session.get("logged_in") is True


def send_cmd(cmd: str) -> str:
    """
    Envía un comando al servidor TCP.
    El servidor TCP se encarga de mandarlo al Arduino por serial.
    """
    with socket.create_connection((TCP_HOST, TCP_PORT), timeout=3) as s:
        s.sendall((cmd.strip() + "\n").encode("utf-8"))

        data = b""
        while b"\n" not in data:
            chunk = s.recv(1024)
            if not chunk:
                break
            data += chunk

        return data.decode("utf-8", errors="ignore").strip()


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username", "").strip()
        pw = request.form.get("password", "")

        if user == APP_USER and check_password_hash(APP_PW_HASH, pw):
            session["logged_in"] = True
            return redirect(url_for("index"))

        return render_template("login.html", error="Usuario o contraseña incorrectos")

    return render_template("login.html", error=None)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    if not is_logged_in():
        return redirect(url_for("login"))

    return render_template("index.html")


# ====== API PARA MOTOR DC CON ENCODER ======
@app.post("/api/motor")
@app.post("/cmd")
def motor_cmd():
    if not is_logged_in():
        return jsonify({
            "ok": False,
            "error": "No autorizado"
        }), 401

    data = request.get_json(silent=True) or {}

    # Puede recibir:
    # {"cmd": "1"}
    # {"cmd": "0"}
    # {"cmd": "2"}
    # {"cmd": "R"}
    cmd = str(data.get("cmd", "")).strip().upper()

    comandos_validos = {
        "1": "Giro lado 1",
        "0": "Motor detenido",
        "2": "Giro lado 2",
        "R": "Vueltas reiniciadas"
    }

    if cmd not in comandos_validos:
        return jsonify({
            "ok": False,
            "error": "Comando no válido. Usa 1, 0, 2 o R."
        }), 400

    try:
        resp = send_cmd(cmd)

        return jsonify({
            "ok": not resp.startswith("ERR"),
            "cmd": cmd,
            "accion": comandos_validos[cmd],
            "resp": resp
        })

    except Exception as e:
        return jsonify({
            "ok": False,
            "cmd": cmd,
            "error": str(e)
        }), 500


@app.get("/api/ping")
def ping():
    if not is_logged_in():
        return jsonify({
            "ok": False,
            "error": "No autorizado"
        }), 401

    return jsonify({
        "ok": True,
        "mensaje": "Servidor Flask activo"
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
