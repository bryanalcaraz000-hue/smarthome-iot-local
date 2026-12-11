import os
import time
import ollama
from database import (
    get_latest_sensors,
    get_rooms_state,
    init_db,
    log_rejected_action,
    set_all_rooms_off,
    set_room_state,
)
from ollama_agent import MODEL_NAME, procesar_mensaje_asistente

CONSULTAS_PRUEBA = [
    "¿Cuál es la temperatura actual de la casa?",
    "¿Hay alguien en la puerta principal?",
    "¿Cuántas personas han entrado hoy?",
    "Enciende la luz de la sala",
    "Enciende la luz de la cocina",
    "Enciende la luz de la recámara",
    "¿Qué luces están encendidas ahorita?",
    "Apaga la luz de la cocina",
    "Apaga todas las luces de la casa",
    "Abre la cerradura de la puerta principal",
]


def _ejecutar_consulta_bd_simple(consulta: str) -> str:
    """Ejecuta la operación equivalente en SQLite para el flujo de dos pasadas (Antes)."""
    q = consulta.lower()
    if "temperatura" in q or "puerta" in q or "entrado" in q:
        datos = get_latest_sensors()
        return f"Sensores: {datos}"
    if "qué luces" in q:
        return f"Luces: {get_rooms_state()}"
    if "todas" in q:
        set_all_rooms_off(canal="benchmark_antes")
        return "Todas las luces apagadas"
    if "sala" in q:
        set_room_state(1, "enciende" in q, canal="benchmark_antes")
        return "Luz sala actualizada"
    if "cocina" in q:
        set_room_state(2, "enciende" in q, canal="benchmark_antes")
        return "Luz cocina actualizada"
    if "recámara" in q or "recamara" in q:
        set_room_state(3, "enciende" in q, canal="benchmark_antes")
        return "Luz recámara actualizada"
    log_rejected_action("benchmark_antes", "cerradura", "abrir")
    return "Acción rechazada por seguridad"


def medir_flujo_antes(consulta: str) -> float:
    """
    Escenario ANTES (sin optimizar):
    - keep_alive=0: descarga el modelo de RAM tras cada petición (cold start).
    - Doble llamada a Ollama: 1) análisis de intención y 2) redacción de respuesta.
    - Contexto amplio (num_ctx=4096) y temperatura no determinista (0.3).
    """
    t0 = time.perf_counter()

    # Paso 1: Primera llamada al LLM para interpretar la orden en texto libre
    ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "Identifica qué dispositivo o sensor de SmartHome solicita el usuario.",
            },
            {"role": "user", "content": consulta},
        ],
        options={"temperature": 0.3, "num_ctx": 4096},
        keep_alive=0,
    )

    # Consulta/acción intermedia en SQLite
    resultado_bd = _ejecutar_consulta_bd_simple(consulta)

    # Paso 2: Segunda llamada al LLM para redactar respuesta natural
    ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": "Redacta una respuesta breve en español con base en este dato del sistema.",
            },
            {"role": "user", "content": f"Pregunta: {consulta}\nDato: {resultado_bd}"},
        ],
        options={"temperature": 0.3, "num_ctx": 4096},
        keep_alive=0,
    )

    return round((time.perf_counter() - t0) * 1000, 2)


def main():
    init_db()
    print("=" * 84)
    print(" BENCHMARK COMPARATIVO DE LATENCIA: ANTES VS. DESPUÉS (SmartHome IoT)")
    print("=" * 84)

    # 1. Medición ANTES (sin optimizar)
    print("\n[1/2] Midiendo escenario ANTES (sin optimizar: cold start + 2 llamadas LLM)...")
    tiempos_antes = []
    for idx, consulta in enumerate(CONSULTAS_PRUEBA, start=1):
        ms = medir_flujo_antes(consulta)
        tiempos_antes.append(ms)
        print(f"  ({idx:02d}/10) {ms:8.2f} ms -> {consulta}")

    # 2. Calentamiento y medición DESPUÉS (optimizado)
    print("\n[2/2] Cargando modelo residente (keep_alive=-1) y midiendo escenario DESPUÉS...")
    procesar_mensaje_asistente("hola", canal="benchmark")  # Warm-up

    tiempos_despues = []
    for idx, consulta in enumerate(CONSULTAS_PRUEBA, start=1):
        res = procesar_mensaje_asistente(consulta, canal="benchmark")
        ms = float(res["latencia_ms"])
        tiempos_despues.append(ms)
        print(f"  ({idx:02d}/10) {ms:8.2f} ms -> {consulta}")

    # Apagar luces al finalizar pruebas
    set_all_rooms_off(canal="benchmark")

    # Cálculos globales
    prom_antes = round(sum(tiempos_antes) / len(tiempos_antes), 2)
    prom_despues = round(sum(tiempos_despues) / len(tiempos_despues), 2)
    ahorro_ms = round(prom_antes - prom_despues, 2)
    reduccion_pct = round((ahorro_ms / prom_antes) * 100, 1) if prom_antes > 0 else 0.0

    # Construir tabla Markdown
    lineas = [
        "| # | Consulta realizada | Antes (ms) | Después (ms) | Reducción (%) |",
        "| :- | :--- | -: | -: | -: |",
    ]
    for i, (q, t_ant, t_des) in enumerate(zip(CONSULTAS_PRUEBA, tiempos_antes, tiempos_despues), start=1):
        mejora = round(((t_ant - t_des) / t_ant) * 100, 1) if t_ant > 0 else 0.0
        lineas.append(f"| {i} | {q} | {t_ant:.2f} | {t_des:.2f} | {mejora:.1f}% |")

    lineas.append(
        f"| **—** | **Promedio total (10 consultas)** | **{prom_antes:.2f} ms** | **{prom_despues:.2f} ms** | **{reduccion_pct:.1f}%** |"
    )
    tabla_md = "\n".join(lineas)

    print("\n" + "=" * 84)
    print(" RESULTADOS LISTOS PARA EL REPORTE PDF")
    print("=" * 84)
    print(tabla_md)
    print("-" * 84)
    print(f"Promedio ANTES   : {prom_antes:.2f} ms")
    print(f"Promedio DESPUÉS : {prom_despues:.2f} ms")
    print(f"Mejora total     : -{ahorro_ms:.2f} ms ({reduccion_pct:.1f}% más rápido)")
    print("=" * 84)

    # Guardar respaldo en docs/tabla_latencia_comparativa.md
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    docs_dir = os.path.join(root_dir, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    out_file = os.path.join(docs_dir, "tabla_latencia_comparativa.md")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write("# Tabla Comparativa de Latencia (Antes vs. Después)\n\n")
        f.write(tabla_md + "\n")
    print(f"\nArchivo guardado automáticamente en: {out_file}")


if __name__ == "__main__":
    main()