# 🏠 SmartHome · Asistente Domótico IoT Local

Sistema integral de automatización residencial basado en **ESP32 DevKit V1**, sensores físicos de temperatura y proximidad, backend local en **Python (Flask)**, persistencia en **SQLite**, interfaz web privada, control remoto vía **Telegram**, procesamiento de **voz (STT/TTS)** e inteligencia artificial local con **Ollama (`qwen2.5:3b`)**.

- **Institución:** Instituto Tecnológico de Nuevo León (ITNL)
- **Materia:** Internet de las Cosas (`IOT-M4`)
- **Docente:** Ing. Mauricio Alberto Álvarez Aspeitia
- **Equipo:** XX

---

## 👥 Integrantes y Responsabilidades

| Integrante | Matrícula | Responsabilidades principales |
| :--- | :--- | :--- |
| **Bryan de Jesús Alcaraz Guzman** | `22480930` | Arquitectura general, backend REST en Flask, base de datos SQLite, agente IA local (`qwen2.5:3b`), motor de voz STT/TTS, bot de Telegram y firmware del ESP32. |
| **Leonardo Yahir Guerrero Martínez** | `22481465` | Armado físico de la maqueta y circuito en protoboard (DHT11, HC-SR04, divisor de voltaje y 3 LEDs), validación eléctrica y pruebas de latencia. |
| **Melissa Magdalena González Vela** | `22480897` | Diseño y pruebas de la interfaz web privada, validación de lista blanca de seguridad, documentación técnica y video demostrativo de respaldo. |

---

## 🏗️ Arquitectura del Sistema

El sistema opera de manera local dentro de la red Wi-Fi privada bajo cuatro capas desacopladas:

1. **Capa Física (`ESP32 DevKit V1`):** Lee temperatura cada 3 s (`DHT11`), detecta presencia y entradas mediante ultrasonido con histéresis (`HC-SR04`) y sincroniza cada 300 ms el estado de las 3 habitaciones (`GPIO 25, 26, 27`) con reconexión Wi-Fi automática.
2. **Capa de Backend y Seguridad (`Flask + SQLite`):** Expone la API REST (`/api/esp32/*` y `/api/chat`), valida sesiones mediante clave privada (`SMARTHOME_KEY`), aplica lista blanca de acciones permitidas y almacena telemetría, eventos y bitácora en `smarthome.db`.
3. **Capa de IA Local y Voz (`Ollama + Whisper + Edge-TTS`):** Interpreta lenguaje natural con `qwen2.5:3b` en salida JSON estructurada (`keep_alive=-1`). Decodifica notas de voz `.ogg` con PyAV, transcribe localmente con `faster-whisper` y responde con audio neuronal (`es-MX-JorgeNeural`).
4. **Capa de Usuario (`Web Dashboard + Telegram`):** Permite monitorear sensores en tiempo real, controlar iluminación individual o general y consultar el historial desde el navegador o el celular.

---

## 🔌 Mapa de Conexiones (Hardware Pinout)

| Componente | Pin ESP32 | Especificaciones y Notas Eléctricas | Estado |
| :--- | :--- | :--- | :--- |
| **Sensor DHT11** (Temperatura) | `GPIO 4` | `VCC` a `3.3V`, `GND` a `GND` (`DATA` con resistencia *pull-up* de `10 kΩ` si aplica). | ✅ Operativo |
| **Sensor HC-SR04** (Puerta) | `TRIG: GPIO 5`<br>`ECHO: GPIO 18` | `VCC` a `VIN` (`5V`). Incluye **divisor de voltaje** (`1 kΩ` + `2 kΩ` a `GND`) en `ECHO` para adaptar `5V → 3.3V`. | ✅ Operativo |
| **Habitación 1 (Sala)** | `GPIO 25` | LED indicador con resistencia limitadora de `220 Ω` a `GND`. | ✅ Operativo |
| **Habitación 2 (Cocina)** | `GPIO 26` | LED indicador con resistencia limitadora de `220 Ω` a `GND`. | ✅ Operativo |
| **Habitación 3 (Recámara)** | `GPIO 27` | LED indicador con resistencia limitadora de `220 Ω` a `GND`. | ✅ Operativo |

---

## 📁 Estructura del Repositorio

```text
smarthome-iot-local/
├── firmware/                      # Proyecto PlatformIO para ESP32 DevKit V1
│   ├── include/
│   │   └── config.example.h       # Plantilla de red Wi-Fi, IP del servidor y pines
│   ├── src/
│   │   └── main.cpp               # Telemetría DHT11, conteo HC-SR04, reconexión Wi-Fi y control GPIO
│   └── platformio.ini             # Configuración de placa (esp32dev) y librerías
├── backend/                       # Servidor central, agente IA y persistencia
│   ├── app.py                     # API REST para ESP32, panel web y seguridad
│   ├── database.py                # Esquema y consultas SQLite (sensores, eventos, auditoría y errores)
│   ├── ollama_agent.py            # Agente local qwen2.5:3b con salida JSON y lista blanca
│   ├── telegram_bot.py            # Bot de Telegram con soporte para texto y notas de voz
│   ├── voice_engine.py            # Transcripción (PyAV + faster-whisper) y síntesis (edge-tts)
│   └── latency_benchmark.py       # Benchmark comparativo de latencia (Antes vs. Después)
├── frontend/                      # Interfaz web privada SmartHome
│   ├── index.html                 # Login, tarjetas de monitoreo, control de luces y chat IA
│   ├── styles.css                 # Tema oscuro responsivo
│   └── app.js                     # Actualización en tiempo real y envío de comandos
├── docs/                          # Reportes, diagramas y resultados de benchmark
├── .env.example                   # Plantilla de variables de entorno
├── .gitignore                     # Excluye credenciales (config.h, .env), .pio/ y *.db
└── requirements.txt               # Dependencias de Python