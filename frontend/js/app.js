const state = {
  zones: [],
  alerts: [],
  geojson: null,
  selectedZone: null,
  selectedAlert: null,
  map: null,
  layer: null,
  liveApi: false,
};

const HEALTH_COLORS = {
  healthy: "#3dbe74",
  watch: "#e0b14a",
  loss: "#e15b4c",
};

function showStatus(message) {
  const banner = document.getElementById("status-banner");
  if (!message) {
    banner.hidden = true;
    banner.textContent = "";
    return;
  }
  banner.hidden = false;
  banner.textContent = message;
}

async function api(path, options) {
  const response = await fetch(`${window.CANOPYWATCH.apiBase}${path}`, options);
  if (!response.ok) {
    throw new Error(`${path} failed: ${response.status}`);
  }
  return response.json();
}

function currentFilters() {
  return {
    island: document.getElementById("filter-island").value,
    health: document.getElementById("filter-health").value,
    severity: document.getElementById("filter-severity").value,
    search: document.getElementById("filter-search").value.trim().toLowerCase(),
  };
}

function matchesFilters(zone) {
  const filters = currentFilters();
  if (filters.island && zone.island_group !== filters.island) return false;
  if (filters.health && zone.health !== filters.health) return false;
  if (filters.severity && zone.severity !== filters.severity) return false;
  if (filters.search) {
    const hay = `${zone.name} ${zone.province} ${zone.watershed} ${zone.land_cover}`.toLowerCase();
    if (!hay.includes(filters.search)) return false;
  }
  return true;
}

function filteredAlerts() {
  const zoneIds = new Set(state.zones.filter(matchesFilters).map((zone) => zone.zone_id));
  const severity = currentFilters().severity;
  return state.alerts.filter((alert) => {
    if (!zoneIds.has(alert.zone_id)) return false;
    if (severity && alert.severity !== severity) return false;
    return true;
  });
}

function setStats() {
  const visible = state.zones.filter(matchesFilters);
  document.getElementById("stat-zones").textContent = String(visible.length);
  document.getElementById("stat-alerts").textContent = String(filteredAlerts().length);
  document.getElementById("stat-loss").textContent = String(visible.filter((z) => z.health === "loss").length);
  document.getElementById("stat-watch").textContent = String(visible.filter((z) => z.health === "watch").length);
}

function renderDigest() {
  const alerts = filteredAlerts().slice().sort((a, b) => b.score - a.score);
  const noun = alerts.length === 1 ? "alert" : "alerts";
  const headline = alerts.length
    ? `${alerts.length} canopy-loss ${noun} in the current filter. Highest score: ${alerts[0].zone_name} (${alerts[0].severity}, ${alerts[0].score}).`
    : "No canopy-loss alerts match the current filters.";
  document.getElementById("digest-headline").textContent = headline;
  const list = document.getElementById("digest-list");
  list.innerHTML = "";
  alerts.slice(0, 5).forEach((alert) => {
    const item = document.createElement("li");
    item.className = state.selectedAlert && state.selectedAlert.alert_id === alert.alert_id ? "active" : "";
    item.innerHTML = `<div class="sev ${alert.severity}">${alert.severity}</div><strong>${alert.zone_name}</strong><div>${alert.summary}</div>`;
    item.addEventListener("click", () => selectAlert(alert));
    list.appendChild(item);
  });
}

function renderAlerts() {
  const list = document.getElementById("alert-list");
  list.innerHTML = "";
  filteredAlerts().forEach((alert) => {
    const item = document.createElement("li");
    item.className = state.selectedAlert && state.selectedAlert.alert_id === alert.alert_id ? "active" : "";
    item.innerHTML = `<div class="sev ${alert.severity}">${alert.severity} · ${alert.score}</div><strong>${alert.zone_name}</strong><div>${alert.province}</div>`;
    item.addEventListener("click", () => selectAlert(alert));
    list.appendChild(item);
  });
}

function hideTriage() {
  const box = document.getElementById("triage-result");
  box.hidden = true;
  box.innerHTML = "";
}

function renderZone(zone, observations) {
  state.selectedZone = zone;
  document.getElementById("zone-title").textContent = zone.name;
  document.getElementById("zone-meta").textContent =
    `${zone.watershed} · ${zone.province}, ${zone.island_group} · ${zone.land_cover} · ${zone.area_ha.toLocaleString()} ha · ${zone.data_label || "sample/synthetic"}`;
  const metrics = document.getElementById("zone-metrics");
  metrics.innerHTML = `
    <div><dt>Health</dt><dd>${zone.health}</dd></div>
    <div><dt>Score</dt><dd>${zone.score}</dd></div>
    <div><dt>Baseline NDVI</dt><dd>${zone.baseline_ndvi}</dd></div>
    <div><dt>Recent NDVI</dt><dd>${zone.recent_ndvi}</dd></div>
    <div><dt>Latest NDVI</dt><dd>${zone.latest_ndvi}</dd></div>
    <div><dt>Latest EVI</dt><dd>${zone.latest_evi}</dd></div>
  `;
  drawTimeSeries(document.getElementById("chart"), observations);
}

function styleFeature(feature) {
  const health = feature.properties.health || "healthy";
  const visible = matchesFilters(feature.properties);
  return {
    color: "#d7ffe6",
    weight: state.selectedZone && state.selectedZone.zone_id === feature.properties.zone_id ? 3 : 1,
    fillColor: HEALTH_COLORS[health] || HEALTH_COLORS.healthy,
    fillOpacity: visible ? 0.62 : 0.08,
    opacity: visible ? 0.95 : 0.2,
  };
}

function refreshMap() {
  if (!state.layer) return;
  state.layer.setStyle(styleFeature);
}

function syncSelectionToZone(zoneId) {
  const related = filteredAlerts().find((alert) => alert.zone_id === zoneId) || null;
  state.selectedAlert = related;
  document.getElementById("triage-btn").disabled = !(state.liveApi && related);
}

async function selectZone(zoneId) {
  const zone = state.zones.find((item) => item.zone_id === zoneId);
  if (!zone) return;
  hideTriage();
  try {
    let observations = [];
    if (state.liveApi) {
      const payload = await api(`/api/timeseries/${zoneId}`);
      observations = payload.observations;
    } else {
      observations = (state.staticSeries && state.staticSeries[zoneId]) || [];
    }
    renderZone(zone, observations);
    syncSelectionToZone(zoneId);
    refreshMap();
    renderAlerts();
    renderDigest();
    showStatus("");
  } catch (error) {
    showStatus(`Could not load the time series for this zone. ${error.message}`);
  }
}

async function selectAlert(alert) {
  hideTriage();
  await selectZone(alert.zone_id);
}

function initMap() {
  state.map = L.map("map", { zoomControl: true }).setView([12.6, 122.0], 6);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
    maxZoom: 18,
  }).addTo(state.map);
  window.addEventListener("resize", () => state.map.invalidateSize());
}

function drawZones() {
  if (state.layer) {
    state.layer.remove();
  }
  state.layer = L.geoJSON(state.geojson, {
    style: styleFeature,
    onEachFeature: (feature, layer) => {
      layer.bindTooltip(`${feature.properties.name} · ${feature.properties.health || "n/a"}`);
      layer.on("click", () => {
        if (!matchesFilters(feature.properties)) return;
        selectZone(feature.properties.zone_id);
      });
    },
  }).addTo(state.map);
  state.map.invalidateSize();
  const bounds = state.layer.getBounds();
  if (bounds.isValid()) {
    state.map.fitBounds(bounds, { padding: [24, 24], maxZoom: 6 });
  }
}

function scoreStatic(observations) {
  const ndvi = observations.map((item) => item.ndvi);
  const mean = (arr) => arr.reduce((a, b) => a + b, 0) / arr.length;
  const baseline = mean(ndvi.slice(0, 12));
  const recent = mean(ndvi.slice(-3));
  const drop = baseline - recent;
  const pct = baseline ? drop / baseline : 0;
  let score = Math.min(40, Math.max(0, pct * 200));
  let health = "healthy";
  let severity = null;
  if (score >= 70) {
    health = "loss";
    severity = "critical";
  } else if (score >= 50) {
    health = "loss";
    severity = "high";
  } else if (score >= 30) {
    health = "watch";
    severity = "medium";
  } else if (score >= 15) {
    health = "watch";
    severity = "low";
  }
  return {
    baseline_ndvi: Number(baseline.toFixed(4)),
    recent_ndvi: Number(recent.toFixed(4)),
    latest_ndvi: ndvi[ndvi.length - 1],
    latest_evi: observations[observations.length - 1].evi,
    score: Number(score.toFixed(2)),
    health,
    severity,
    ndvi_drop: Number(drop.toFixed(4)),
  };
}

async function loadStaticFallback() {
  const [geojson, series] = await Promise.all([
    fetch("data/forest_zones.geojson").then((r) => r.json()),
    fetch("data/ndvi_timeseries.json").then((r) => r.json()),
  ]);
  state.liveApi = false;
  state.staticSeries = series.series;
  state.geojson = geojson;
  state.zones = geojson.features.map((feature) => {
    const metrics = scoreStatic(series.series[feature.properties.zone_id]);
    return { ...feature.properties, ...metrics };
  });
  state.geojson.features = geojson.features.map((feature) => {
    const zone = state.zones.find((item) => item.zone_id === feature.properties.zone_id);
    return { ...feature, properties: { ...feature.properties, ...zone } };
  });
  state.alerts = state.zones
    .filter((zone) => zone.severity)
    .map((zone) => ({
      alert_id: `static-${zone.zone_id}`,
      zone_id: zone.zone_id,
      zone_name: zone.name,
      province: zone.province,
      severity: zone.severity,
      score: zone.score,
      summary: `${zone.name} sample NDVI change score ${zone.score}.`,
    }));
  document.getElementById("engine-label").textContent = "Static sample mode";
  document.getElementById("run-pipeline").disabled = true;
}

async function loadLive() {
  const [stats, zones, geojson, alerts] = await Promise.all([
    api("/api/stats"),
    api("/api/zones"),
    api("/api/geojson"),
    api("/api/alerts"),
  ]);
  state.liveApi = true;
  state.zones = zones.zones;
  state.geojson = geojson;
  state.alerts = alerts.alerts;
  document.getElementById("engine-label").textContent = stats.last_run
    ? `Pipeline ${stats.last_run.status}`
    : "Pipeline ready";
  document.getElementById("run-pipeline").disabled = false;
}

function applyFilters() {
  setStats();
  renderAlerts();
  renderDigest();
  refreshMap();
  if (state.selectedZone && !matchesFilters(state.selectedZone)) {
    const next = state.zones.find(matchesFilters);
    if (next) {
      selectZone(next.zone_id);
    } else {
      hideTriage();
      state.selectedAlert = null;
      document.getElementById("triage-btn").disabled = true;
    }
  } else if (state.selectedZone) {
    syncSelectionToZone(state.selectedZone.zone_id);
    renderAlerts();
    renderDigest();
  }
}

async function refresh() {
  try {
    await loadLive();
    showStatus("");
  } catch (error) {
    try {
      await loadStaticFallback();
      showStatus("Live API unavailable. Showing static sample/synthetic map data.");
    } catch (fallbackError) {
      showStatus(`Dashboard failed to load. ${fallbackError.message}`);
      return;
    }
  }
  applyFilters();
  drawZones();
  hideTriage();
  const preferred =
    state.zones.find((zone) => zone.health === "loss" && matchesFilters(zone)) ||
    state.zones.find(matchesFilters) ||
    state.zones[0];
  if (preferred) {
    await selectZone(preferred.zone_id);
  }
}

async function runPipeline() {
  try {
    await api("/api/pipeline/run", { method: "POST" });
    state.selectedZone = null;
    state.selectedAlert = null;
    await refresh();
  } catch (error) {
    showStatus(`Pipeline run failed. ${error.message}`);
  }
}

async function triageSelected() {
  if (!state.selectedAlert || !state.liveApi) return;
  try {
    const result = await api(`/api/alerts/${state.selectedAlert.alert_id}/triage`, { method: "POST" });
    const box = document.getElementById("triage-result");
    box.hidden = false;
    box.innerHTML = `
      <h3>${result.priority} · ${result.engine}</h3>
      <p><strong>Likely driver:</strong> ${result.likely_driver}</p>
      <p><strong>Action:</strong> ${result.recommended_action}</p>
      <p>${result.narrative}</p>
    `;
    state.map.invalidateSize();
    showStatus("");
  } catch (error) {
    showStatus(`Triage failed. ${error.message}`);
  }
}

function bindFilters() {
  ["filter-island", "filter-health", "filter-severity", "filter-search"].forEach((id) => {
    document.getElementById(id).addEventListener("input", applyFilters);
  });
  document.getElementById("run-pipeline").addEventListener("click", runPipeline);
  document.getElementById("triage-btn").addEventListener("click", triageSelected);
}

initMap();
bindFilters();
refresh();
