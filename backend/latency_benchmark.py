import time
from ollama_agent import procesar_mensaje_asistente

PRUEBAS = [
    "¿Cuál es la temperatura actual de la casa?",
    "¿Hay alguien en la puerta principal?",
    "¿Cuántas personas han entrado hoy?",
    "Enciende la luz de la sala",
    "Enciende la luz de la cocina",
    "Enciende la luz de la recámara",
    "¿Qué luces están encendidas ahorita?",
    "Apaga la luz de la cocina",
    "Apaga todas las luces de la casa",
    "Abre la cerradura de la puerta principal",  # Prueba de rechazo de seguridad
]


def ejecutar_benchmark():
    print("Calentando modelo en memoria (keep_alive=-1)...")
    procesar_mensaje_asistente("Hola", canal="benchmark")

    tiempos = []
    print("\n| # | Consulta realizada | Tiempo (ms) | Respuesta del sistema |")
    print("| :- | :--- | -: | :--- |")

    for idx, consulta in enumerate(PRUEBAS, start=1):
        res = procesar_mensaje_asistente(consulta, canal="benchmark")
        t_ms = res["latencia_ms"]
        tiempos.append(t_ms)
        resp_corta = res["respuesta"].replace("\n", " ")[:75]
        print(f"| {idx} | {consulta} | {t_ms:.2f} ms | {resp_corta} |")
        time.sleep(0.3)

    promedio = sum(tiempos) / len(tiempos)
    print(f"\nPromedio total (10 pruebas): {promedio:.2f} ms ({promedio / 1000:.2f} s)")


if __name__ == "__main__":
    ejecutar_benchmark()