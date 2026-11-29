let accessKey = "";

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

  const btn1 = document.getElementById("btn-room-1");
  const encendida = data.dispositivos.habitacion_1;
  btn1.textContent = `Habitación 1 (Sala): ${encendida ? "ENCENDIDA" : "APAGADA"}`;
  btn1.classList.toggle("active", encendida);

  const lista = document.getElementById("history-list");
  lista.innerHTML = "";
  data.eventos_recientes.forEach((ev) => {
    const li = document.createElement("li");
    li.textContent = `[${ev.timestamp}] Entrada #${ev.conteo_total} (${ev.distancia_cm} cm)`;
    lista.appendChild(li);
  });
}

async function toggleHabitacion(id) {
  await fetch(`/api/rooms/${id}/toggle`, {
    method: "POST",
    headers: { "X-Access-Key": accessKey },
  });
  actualizarPanel();
}