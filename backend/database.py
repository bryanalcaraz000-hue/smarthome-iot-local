import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "smarthome.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS lecturas_sensores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperatura_c REAL NOT NULL,
                presencia_puerta INTEGER NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS eventos_acceso (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo_evento TEXT NOT NULL,
                conteo_total INTEGER NOT NULL,
                distancia_cm REAL NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS historial_acciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                canal TEXT NOT NULL,
                dispositivo TEXT NOT NULL,
                accion TEXT NOT NULL,
                estado_final INTEGER NOT NULL,
                autorizado INTEGER NOT NULL DEFAULT 1,
                latencia_ms REAL DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS dispositivos (
                id INTEGER PRIMARY KEY,
                nombre TEXT UNIQUE NOT NULL,
                estado INTEGER NOT NULL DEFAULT 0
            );

            INSERT OR IGNORE INTO dispositivos (id, nombre, estado) VALUES
                (1, 'habitacion_1', 0),
                (2, 'habitacion_2', 0),
                (3, 'habitacion_3', 0);
        """)


def insert_telemetry(temperatura_c: float, presencia: bool):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO lecturas_sensores (temperatura_c, presencia_puerta) VALUES (?, ?)",
            (temperatura_c, int(presencia)),
        )


def insert_access_event(distancia_cm: float) -> int:
    with get_connection() as conn:
        row = conn.execute("SELECT COALESCE(MAX(conteo_total), 0) AS total FROM eventos_acceso").fetchone()
        nuevo_total = row["total"] + 1
        conn.execute(
            "INSERT INTO eventos_acceso (tipo_evento, conteo_total, distancia_cm) VALUES ('ENTRADA', ?, ?)",
            (nuevo_total, distancia_cm),
        )
        return nuevo_total


def get_rooms_state() -> dict:
    with get_connection() as conn:
        rows = conn.execute("SELECT nombre, estado FROM dispositivos").fetchall()
        return {row["nombre"]: bool(row["estado"]) for row in rows}


def set_room_state(room_id: int, estado: bool, canal: str = "web", latencia_ms: float = 0.0) -> bool:
    dispositivo = f"habitacion_{room_id}"
    accion = "ENCENDER" if estado else "APAGAR"
    with get_connection() as conn:
        conn.execute("UPDATE dispositivos SET estado = ? WHERE id = ?", (int(estado), room_id))
        conn.execute(
            """INSERT INTO historial_acciones (canal, dispositivo, accion, estado_final, autorizado, latencia_ms)
               VALUES (?, ?, ?, ?, 1, ?)""",
            (canal, dispositivo, accion, int(estado), latencia_ms),
        )
    return estado


def get_dashboard_data() -> dict:
    with get_connection() as conn:
        ultima_lectura = conn.execute(
            "SELECT temperatura_c, presencia_puerta, timestamp FROM lecturas_sensores ORDER BY id DESC LIMIT 1"
        ).fetchone()
        ultimo_evento = conn.execute(
            "SELECT COALESCE(MAX(conteo_total), 0) AS total FROM eventos_acceso"
        ).fetchone()
        eventos = conn.execute(
            "SELECT tipo_evento, conteo_total, distancia_cm, timestamp FROM eventos_acceso ORDER BY id DESC LIMIT 8"
        ).fetchall()
        acciones = conn.execute(
            "SELECT canal, dispositivo, accion, timestamp FROM historial_acciones ORDER BY id DESC LIMIT 8"
        ).fetchall()

    return {
        "temperatura_c": ultima_lectura["temperatura_c"] if ultima_lectura else None,
        "presencia_puerta": bool(ultima_lectura["presencia_puerta"]) if ultima_lectura else False,
        "ultima_actualizacion": ultima_lectura["timestamp"] if ultima_lectura else None,
        "conteo_entradas": ultimo_evento["total"],
        "dispositivos": get_rooms_state(),
        "eventos_recientes": [dict(e) for e in eventos],
        "acciones_recientes": [dict(a) for a in acciones],
    }