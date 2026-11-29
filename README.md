# 🏠 SmartHome · Asistente Domótico IoT Local

Sistema de automatización residencial basado en **ESP32 DevKit V1**, sensores físicos de temperatura y proximidad, backend local en **Python (Flask)**, persistencia en **SQLite**, interfaz web privada e integración proyectada con **Ollama (IA local)**, **Telegram** y **voz personalizada (STT/TTS)**.

* **Institución:** Instituto Tecnológico de Nuevo León (ITNL)
* **Materia:** Internet de las Cosas (`IOT-M4`)
* **Equipo:** 

## 🔌 Mapa de Conexiones (Hardware Pinout)

| Componente | Pin ESP32 | Especificaciones y Notas Eléctricas | Estado |
| :--- | :--- | :--- | :--- |
| **Sensor DHT11** (Temperatura) | `GPIO 4` | `VCC` a `3.3V`, `GND` a `GND` (resistencia *pull-up* de `10 kΩ` en `DATA` si usa módulo de 4 pines). | ✅ Avance 1 |
| **Sensor HC-SR04** (Puerta) | `TRIG: GPIO 5`<br>`ECHO: GPIO 18` | `VCC` a `VIN` (`5V`). Incluye **divisor de voltaje** (`1 kΩ` + `2 kΩ` a `GND`) en `ECHO` para adaptar `5V → 3.3V`. | ✅ Avance 1 |
| **Habitación 1 (Sala)** | `GPIO 25` | LED indicador con resistencia limitadora de `220 Ω` a `GND`. | ✅ Avance 1 |
| **Habitación 2 (Cocina)** | `GPIO 26` | LED indicador con resistencia limitadora de `220 Ω` a `GND`. | ⏳ Avance 2 |
| **Habitación 3 (Recámara)** | `GPIO 27` | LED indicador con resistencia limitadora de `220 Ω` a `GND`. | ⏳ Avance 2 |

---

## 📁 Estructura del Repositorio

```text
smarthome-iot-local/
├── firmware/                      # Proyecto PlatformIO para ESP32 DevKit V1
│   ├── include/
│   │   └── config.example.h       # Plantilla de red Wi-Fi, IP del servidor y pines
│   ├── src/
│   │   └── main.cpp               # Lectura DHT11, conteo con histéresis HC-SR04 y control de luces
│   └── platformio.ini             # Configuración de placa (esp32dev) y dependencias
├── backend/                       # Servidor central, API REST y persistencia
│   ├── app.py                     # Rutas HTTP para ESP32 y panel privado
│   ├── database.py                # Creación automática de tablas y consultas SQLite
│   ├── ollama_agent.py            # Módulo reservado para IA local (Avance 2)
│   ├── telegram_bot.py            # Módulo reservado para bot Telegram (Avance 2)
│   ├── voice_engine.py            # Módulo reservado para STT/TTS (Avance 2)
│   └── latency_benchmark.py       # Módulo reservado para pruebas de latencia (Avance 2)
├── frontend/                      # Interfaz web privada SmartHome
│   ├── index.html                 # Acceso privado y dashboard de monitoreo
│   ├── styles.css                 # Diseño visual responsivo en tema oscuro
│   └── app.js                     # Sincronización periódica y control de dispositivos
├── docs/                          # Diagramas y respaldos documentales
├── .env.example                   # Plantilla de variables de entorno
├── .gitignore                     # Excluye credenciales (config.h, .env), .pio/ y *.db
├── requirements.txt