"use strict";

const element = id => document.getElementById(id);
const buttons = Array.from(document.querySelectorAll(".controls button"));
const filter = element("log-filter");
const figures = new Intl.NumberFormat("fr-TN", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const clock = new Intl.DateTimeFormat("fr-TN", {timeZone: "UTC", dateStyle: "short", timeStyle: "medium"});
const shortClock = new Intl.DateTimeFormat("fr-TN", {timeZone: "UTC", hour: "2-digit", minute: "2-digit", second: "2-digit"});
const eventLabels = {accepted: "Connexion", rejected: "Refus", disconnect: "Déconnexion"};
const replies = {
  pending: "retour attendu", observed: "retour correspondant reçu",
  timeout: "délai dépassé", interrupted: "connexion interrompue"
};
let history = [];
let platform = null;
let sending = false;

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.message || "Requête impossible");
  return data;
}

function updateControls() {
  for (const button of buttons) {
    button.disabled = sending || !platform?.subscribed || !platform?.device_recent
      || platform?.request?.status === "pending";
  }
}

function updateState(state) {
  platform = state;
  element("connection").textContent = state.connected ? "Broker connecté" : "Broker indisponible";
  element("connection").classList.toggle("live", state.connected);
  element("connection").title = state.link_detail;
  element("mode").textContent = state.mode === "hardened" ? "Durci" : "Vulnérable · labo";
  element("transport").textContent = state.transport;
  element("source").textContent = state.source === "simulator" ? "ESP32 simulé · synthétique" : "ESP32 physique · mode configuré";
  element("device").textContent = state.device_recent ? "Télémétrie récente" : "Aucune télémétrie récente";
  element("seen").textContent = state.last_seen ? shortClock.format(new Date(state.last_seen)) + " UTC" : "—";
  element("announcement").textContent = state.announcement
    ? "Annonce : " + state.announcement.client_id + (state.announcement.retained ? " (retenue)" : "")
    : "Annonce MQTT indisponible";
  element("reported").textContent = state.reported
    ? state.reported.state + " · " + shortClock.format(new Date(state.reported.received_at)) + " UTC"
      + (state.reported.retained ? " (retenu)" : "")
    : "Aucun retour reçu";
  element("requested").textContent = state.request
    ? state.request.state + " · " + replies[state.request.status]
    : "Aucune commande";
  updateControls();
}

function chart(id, key, color) {
  const canvas = element(id);
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  ctx.font = "11px system-ui";
  ctx.fillStyle = "#485d76";

  if (!history.length) {
    ctx.fillText("Aucune mesure enregistrée", 4, 25);
    return;
  }
  const values = history.map(row => row[key]);
  const start = Date.parse(history[0].received_at);
  const end = Date.parse(history.at(-1).received_at);
  const min = Math.floor(Math.min(...values)) - 0.5;
  const max = Math.ceil(Math.max(...values)) + 0.5;
  const x = time => 34 + (width - 42) * ((time - start) / Math.max(1, end - start));
  const y = value => 10 + (height - 34) * (1 - (value - min) / (max - min));
  ctx.strokeStyle = "#dae4ef";
  for (const level of [min, (max + min) / 2, max]) {
    ctx.beginPath();
    ctx.moveTo(33, y(level));
    ctx.lineTo(width - 6, y(level));
    ctx.stroke();
    ctx.fillText(figures.format(level), 0, y(level) + 3);
  }
  ctx.beginPath();
  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  history.forEach((row, index) => {
    const point = [x(Date.parse(row.received_at)), y(row[key])];
    if (index === 0) ctx.moveTo(...point);
    else ctx.lineTo(...point);
  });
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(x(end), y(values.at(-1)), 3, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.fillStyle = "#485d76";
  ctx.fillText(shortClock.format(new Date(start)), 34, height - 5);
  if (start !== end && width > 145) {
    const label = shortClock.format(new Date(end));
    ctx.fillText(label, width - 6 - ctx.measureText(label).width, height - 5);
  }
}

function drawCharts() {
  chart("temp-chart", "temperature", "#1b54aa");
  chart("hum-chart", "humidity", "#157663");
}

function updateHistory(rows) {
  history = rows;
  const latest = rows.at(-1);
  element("temperature").textContent = latest ? figures.format(latest.temperature) : "—";
  element("humidity").textContent = latest ? figures.format(latest.humidity) : "—";
  element("history-info").textContent = latest
    ? rows.length + " mesure(s) affichée(s) · dernière mesure le " + clock.format(new Date(latest.received_at)) + " UTC"
    : "En attente des premières mesures.";
  drawCharts();
}

function updateLog(log) {
  const rows = log.events.map(event => {
    const tr = document.createElement("tr");
    const time = tr.insertCell();
    time.textContent = clock.format(new Date(event.timestamp));
    const tag = document.createElement("span");
    tag.className = "tag " + event.category;
    tag.textContent = eventLabels[event.category];
    tr.insertCell().append(tag);
    tr.insertCell().textContent = event.description;
    return tr;
  });
  element("log-events").replaceChildren(...rows);
  element("log-empty").hidden = rows.length > 0;
  element("log-empty").textContent = log.available
    ? "Aucun événement récent pour ce filtre." : "Fichier journal du broker indisponible.";
}

async function refresh() {
  const category = filter.value;
  const error = element("page-error");
  try {
    const [state, rows, log] = await Promise.all([
      api("/api/state"), api("/api/history"), api("/api/log?category=" + category)
    ]);
    updateState(state);
    updateHistory(rows);
    if (category === filter.value) updateLog(log);
    error.hidden = true;
  } catch (failure) {
    platform = null;
    updateControls();
    error.textContent = "Actualisation interrompue. " + failure.message;
    error.hidden = false;
  }
  window.setTimeout(refresh, 1500);
}

for (const button of buttons) {
  button.addEventListener("click", async () => {
    sending = true;
    updateControls();
    try {
      const result = await api("/api/relay", {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-MQTT-Control": "1"},
        body: JSON.stringify({state: button.value})
      });
      element("relay-message").textContent = result.message;
      updateState(await api("/api/state"));
    } catch (failure) {
      element("relay-message").textContent = failure.message;
    } finally {
      sending = false;
      updateControls();
    }
  });
}

filter.addEventListener("change", async () => {
  const category = filter.value;
  try {
    const log = await api("/api/log?category=" + category);
    if (category === filter.value) updateLog(log);
  } catch {
    element("log-empty").textContent = "Lecture du journal indisponible.";
    element("log-empty").hidden = false;
  }
});
window.addEventListener("resize", drawCharts);
refresh();
