import os
import time
from flask import Flask, jsonify, request
from flask_cors import CORS
from database import (
    get_dashboard_data,
    get_rooms_state,
    init_db,
    insert_access_event,
    insert_telemetry,
    set_room_state,
)

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
ACCESS_KEY = os.getenv("SMARTHOME_KEY", "iot2026")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
CORS(app)
init_db()


def is_authorized(req) -> bool:
    return req.headers.get("X-Access-Key") == ACCESS_KEY


@app.route("/")
def index():
    return app.send_static_file("index.html")


# --- Endpoints para el ESP32 ---
@app.route("/api/esp32/telemetry", methods=["POST"])
def esp32_telemetry():
    data = request.get_json(silent=True) or {}
    temp = data.get("temperatura")
    presencia = bool(data.get("presencia", False))
    if temp is not None:
        insert_telemetry(float(temp), presencia)
    return jsonify({"ok": True})


@app.route("/api/esp32/event", methods=["POST"])
def esp32_event():
    data = request.get_json(silent=True) or {}
    distancia = float(data.get("distancia_cm", 0.0))
    total = insert_access_event(distancia)
    return jsonify({"ok": True, "conteo_total": total})


@app.route("/api/esp32/state", methods=["GET"])
def esp32_state():
    return jsonify(get_rooms_state())


# --- Endpoints privados para Interfaz Web ---
@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    if not is_authorized(request):
        return jsonify({"error": "No autorizado"}), 401
    return jsonify(get_dashboard_data())


@app.route("/api/rooms/<int:room_id>/toggle", methods=["POST"])
def toggle_room(room_id: int):
    if not is_authorized(request):
        return jsonify({"error": "No autorizado"}), 401
    if room_id not in (1, 2, 3):
        return jsonify({"error": "Habitación inválida"}), 400

    t0 = time.perf_counter()
    estados = get_rooms_state()
    nuevo_estado = not estados[f"habitacion_{room_id}"]
    latencia_ms = round((time.perf_counter() - t0) * 1000, 2)
    set_room_state(room_id, nuevo_estado, canal="web", latencia_ms=latencia_ms)
    return jsonify({"ok": True, "habitacion": room_id, "estado": nuevo_estado})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)