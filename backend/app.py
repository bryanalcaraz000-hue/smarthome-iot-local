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
    log_error,
    set_all_rooms_off,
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
    try:
        data = request.get_json(silent=True) or {}
        temp = data.get("temperatura")
        presencia = bool(data.get("presencia", False))
        if temp is None:
            log_error("ESP32_DHT11", "Paquete de telemetría recibido sin temperatura")
            return jsonify({"ok": False, "error": "Temperatura faltante"}), 400
        insert_telemetry(float(temp), presencia)
        return jsonify({"ok": True})
    except Exception as exc:
        log_error("API_TELEMETRY", str(exc))
        return jsonify({"ok": False, "error": "Error interno"}), 500


@app.route("/api/esp32/event", methods=["POST"])
def esp32_event():
    try:
        data = request.get_json(silent=True) or {}
        distancia = float(data.get("distancia_cm", 0.0))
        total = insert_access_event(distancia)
        return jsonify({"ok": True, "conteo_total": total})
    except Exception as exc:
        log_error("API_EVENT", str(exc))
        return jsonify({"ok": False, "error": "Error registrando evento"}), 500


@app.route("/api/esp32/state", methods=["GET"])
def esp32_state():
    return jsonify(get_rooms_state())


# --- Endpoints privados para Interfaz Web y Asistente ---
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
        log_error("CONTROL_LUCES", f"Intento de acceso a habitación inexistente: {room_id}")
        return jsonify({"error": "Habitación inválida"}), 400

    t0 = time.perf_counter()
    estados = get_rooms_state()
    nuevo_estado = not estados[f"habitacion_{room_id}"]
    latencia_ms = round((time.perf_counter() - t0) * 1000, 2)
    set_room_state(room_id, nuevo_estado, canal="web", latencia_ms=latencia_ms)
    return jsonify({"ok": True, "habitacion": room_id, "estado": nuevo_estado})


@app.route("/api/rooms/all/off", methods=["POST"])
def turn_off_all():
    if not is_authorized(request):
        return jsonify({"error": "No autorizado"}), 401
    t0 = time.perf_counter()
    latencia_ms = round((time.perf_counter() - t0) * 1000, 2)
    set_all_rooms_off(canal="web", latencia_ms=latencia_ms)
    return jsonify({"ok": True})


@app.route("/api/chat", methods=["POST"])
def chat_assistant():
    if not is_authorized(request):
        return jsonify({"error": "No autorizado"}), 401

    data = request.get_json(silent=True) or {}
    mensaje = (data.get("mensaje") or "").strip()
    if not mensaje:
        return jsonify({"error": "Mensaje vacío"}), 400

    try:
        from ollama_agent import procesar_mensaje_asistente
        resultado = procesar_mensaje_asistente(mensaje, canal="web")
        return jsonify(resultado)
    except ImportError:
        return jsonify({
            "respuesta": "El módulo ollama_agent.py aún está pendiente de configurar.",
            "latencia_ms": 0,
        })
    except Exception as exc:
        log_error("OLLAMA_AGENT", str(exc))
        return jsonify({
            "respuesta": f"Error al consultar el asistente local: {exc}",
            "latencia_ms": 0,
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)