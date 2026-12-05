let accessKey = "";

const ROOM_LABELS = {
  1: "Habitación 1 (Sala)",
  2: "Habitación 2 (Cocina)",
  3: "Habitación 3 (Recámara)",
};

async function iniciarSesion() {
  accessKey = document.getElementById("access-key").value;
  const res = await fetch("/api/dashboard", { headers: { "X-Access-Key": accessKey } });
  if (res.ok) {
    document.getElementById("login-box").classList.add("hidden");
    document.getElementById("dashboard").classList.remove("hidden");
    actualizarPanel();
    setInterval(actualizarPanel, 2000);
  } else {
    document.getElementById("login-error").textContent = "Clave incorrecta.";
  }
}

async function actualizarPanel() {
  const res = await fetch("/api/dashboard", { headers: { "X-Access-Key": accessKey } });
  if (!res.ok) return;
  const data = await res.json();

  document.getElementById("temp-val").textContent =
    data.temperatura_c !== null ? `${data.temperatura_c.toFixed(1)} °C` : "-- °C";
  document.getElementById("door-val").textContent =
    data.presencia_puerta ? "Persona detectada" : "Libre";
  document.getElementById("count-val").textContent = data.conteo_entradas;

  [1, 2, 3].forEach((id) => {
    const btn = document.getElementById(`btn-room-${id}`);
    const encendida = data.dispositivos[`habitacion_${id}`];
    btn.textContent = `${ROOM_LABELS[id]}: ${encendida ? "ENCENDIDA" : "APAGADA"}`;
    btn.classList.toggle("active", encendida);
  });

  const listaEventos = document.getElementById("history-list");
  listaEventos.innerHTML = "";
  data.eventos_recientes.forEach((ev) => {
    const li = document.createElement("li");
    li.textContent = `[${ev.timestamp}] Entrada #${ev.conteo_total} (${ev.distancia_cm} cm)`;
    listaEventos.appendChild(li);
  });

  const listaAcciones = document.getElementById("actions-list");
  listaAcciones.innerHTML = "";
  data.acciones_recientes.forEach((ac) => {
    const li = document.createElement("li");
    const estadoTag = ac.autorizado ? "OK" : "BLOQUEADO";
    li.textContent = `[${ac.canal.toUpperCase()} · ${estadoTag}] ${ac.dispositivo} → ${ac.accion} (${ac.latencia_ms} ms)`;
    listaAcciones.appendChild(li);
  });
}

async function toggleHabitacion(id) {
  await fetch(`/api/rooms/${id}/toggle`, {
    method: "POST",
    headers: { "X-Access-Key": accessKey },
  });
  actualizarPanel();
}

async function apagarTodas() {
  await fetch("/api/rooms/all/off", {
    method: "POST",
    headers: { "X-Access-Key": accessKey },
  });
  actualizarPanel();
}

function agregarBurbuja(texto, tipo, latencia = null) {
  const box = document.getElementById("chat-box");
  const div = document.createElement("div");
  div.className = `msg ${tipo}`;
  div.textContent = texto;
  if (latencia !== null && latencia > 0) {
    const small = document.createElement("small");
    small.textContent = `Tiempo de respuesta: ${latencia} ms`;
    div.appendChild(small);
  }
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

async function enviarMensaje() {
  const input = document.getElementById("chat-input");
  const btn = document.getElementById("chat-send-btn");
  const mensaje = input.value.trim();
  if (!mensaje) return;

  agregarBurbuja(mensaje, "user");
  input.value = "";
  btn.disabled = true;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Access-Key": accessKey,
      },
      body: JSON.stringify({ mensaje }),
    });
    const data = await res.json();
    agregarBurbuja(data.respuesta || "Sin respuesta.", "bot", data.latencia_ms);
    actualizarPanel();
  } catch (err) {
    agregarBurbuja("Error de conexión con el servidor.", "bot");
  } finally {
    btn.disabled = false;
    input.focus();
  }
}