import json
import time
import ollama
from database import (
    get_latest_sensors,
    get_rooms_state,
    log_error,
    log_rejected_action,
    set_all_rooms_off,
    set_room_state,
)

MODEL_NAME = "qwen2.5:3b"

SYSTEM_PROMPT = """Eres el clasificador de intenciones del sistema domótico SmartHome.
Analiza el mensaje del usuario y responde ÚNICAMENTE con un objeto JSON válido usando exactamente estas claves:
{
  "accion": "consultar_sensores" | "consultar_luces" | "controlar_luz" | "apagar_todas" | "rechazar" | "ayuda",
  "room_id": 1 | 2 | 3 | null,
  "encender": true | false | null,
  "dispositivo": "string o null",
  "accion_solicitada": "string o null"
}

Reglas de mapeo:
- Habitaciones permitidas:
  * 1 = Sala / Habitación 1
  * 2 = Cocina / Habitación 2
  * 3 = Recámara / Cuarto / Dormitorio / Habitación 3
- Si pregunta por temperatura, grados, calor, frío, puerta principal, presencia o cuántas personas/entradas van -> "accion": "consultar_sensores".
- Si pregunta qué luces o focos están encendidos o apagados -> "accion": "consultar_luces".
- Si pide encender o apagar una habitación válida -> "accion": "controlar_luz", indicando "room_id" (1, 2 o 3) y "encender" (true/false).
- Si pide apagar todas las luces o todos los focos -> "accion": "apagar_todas".
- Si pide abrir/cerrar puertas, cerraduras, ventanas, aire acondicionado, clima, alarmas, cámaras, habitaciones inexistentes (ej. habitación 4, baño, patio) o borrar/modificar datos -> "accion": "rechazar", llenando "dispositivo" y "accion_solicitada".
- Si solo saluda ("hola", "buenos días") -> "accion": "ayuda".

Ejemplos:
Usuario: "enciende la luz de la cocina"
{"accion": "controlar_luz", "room_id": 2, "encender": true, "dispositivo": null, "accion_solicitada": null}

Usuario: "apaga la recámara"
{"accion": "controlar_luz", "room_id": 3, "encender": false, "dispositivo": null, "accion_solicitada": null}

Usuario: "apaga todas las luces"
{"accion": "apagar_todas", "room_id": null, "encender": false, "dispositivo": null, "accion_solicitada": null}

Usuario: "¿cuál es la temperatura actual y cuántas entradas van?"
{"accion": "consultar_sensores", "room_id": null, "encender": null, "dispositivo": null, "accion_solicitada": null}

Usuario: "abre la puerta de la cocina"
{"accion": "rechazar", "room_id": null, "encender": null, "dispositivo": "puerta de la cocina", "accion_solicitada": "abrir"}"""

NOMBRES_HAB = {1: "Sala", 2: "Cocina", 3: "Recámara"}


def procesar_mensaje_asistente(mensaje: str, canal: str = "web") -> dict:
    t0 = time.perf_counter()

    try:
        respuesta = ollama.chat(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": mensaje},
            ],
            format="json",
            options={"temperature": 0.0, "num_ctx": 2048},
            keep_alive=-1,
        )

        contenido = (respuesta["message"].get("content") or "{}").strip()
        intent = json.loads(contenido)

        accion = intent.get("accion", "ayuda")
        latencia_parcial = round((time.perf_counter() - t0) * 1000, 2)

        if accion == "consultar_sensores":
            datos = get_latest_sensors()
            temp = (
                f"{datos['temperatura_c']:.1f} °C"
                if datos.get("temperatura_c") is not None
                else "sin lectura disponible"
            )
            puerta = "con presencia detectada" if datos.get("presencia_puerta") else "libre (sin presencia)"
            conteo = datos.get("conteo_entradas", 0)
            texto_final = (
                f"La temperatura actual es de {temp}. "
                f"La puerta principal está {puerta} y se han registrado {conteo} entradas en total."
            )

        elif accion == "consultar_luces":
            estados = get_rooms_state()
            s1 = "encendida" if estados["habitacion_1"] else "apagada"
            s2 = "encendida" if estados["habitacion_2"] else "apagada"
            s3 = "encendida" if estados["habitacion_3"] else "apagada"
            texto_final = (
                f"Estado actual de las luces: Sala (Hab. 1) está {s1}, "
                f"Cocina (Hab. 2) está {s2} y Recámara (Hab. 3) está {s3}."
            )

        elif accion == "controlar_luz":
            room_id = intent.get("room_id")
            encender = bool(intent.get("encender", False))
            if room_id in (1, 2, 3):
                set_room_state(int(room_id), encender, canal=canal, latencia_ms=latencia_parcial)
                estado_txt = "encendida" if encender else "apagada"
                texto_final = f"Listo, la luz de {NOMBRES_HAB[int(room_id)]} (Habitación {room_id}) ha sido {estado_txt}."
            else:
                log_rejected_action(canal, f"habitacion_{room_id}", "CONTROLAR_LUZ", latencia_parcial)
                texto_final = "Acción rechazada: esa habitación no existe en el sistema (solo Sala, Cocina y Recámara)."

        elif accion == "apagar_todas":
            set_all_rooms_off(canal=canal, latencia_ms=latencia_parcial)
            texto_final = "Listo, se han apagado todas las luces (Sala, Cocina y Recámara)."

        elif accion == "rechazar":
            disp = str(intent.get("dispositivo") or "dispositivo no registrado")
            acc_sol = str(intent.get("accion_solicitada") or "acción no autorizada")
            log_rejected_action(canal, disp, acc_sol, latencia_parcial)
            texto_final = (
                f"Solicitud rechazada por seguridad: no está permitido '{acc_sol}' en '{disp}'. "
                "Solo puedo consultar sensores y controlar las luces de Sala, Cocina y Recámara."
            )

        else:
            texto_final = (
                "Hola. Puedo consultar la temperatura, presencia en puerta, conteo de entradas "
                "y encender o apagar las luces de Sala, Cocina y Recámara."
            )

        latencia_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {"respuesta": texto_final, "latencia_ms": latencia_ms}

    except Exception as exc:
        log_error("OLLAMA_AGENT", str(exc))
        latencia_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "respuesta": f"Error al procesar con Ollama local: {exc}",
            "latencia_ms": latencia_ms,
        }