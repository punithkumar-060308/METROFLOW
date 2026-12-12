import axios from "axios";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 20000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("metroflow_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export async function loginUser(username, password) {
  const { data } = await apiClient.post("/auth/login", { username, password });
  return data;
}

export async function registerUser({ username, email, password, role = "admin" }) {
  const { data } = await apiClient.post("/auth/register", { username, email, password, role });
  return data;
}

export async function fetchCurrentUser() {
  const { data } = await apiClient.get("/auth/me");
  return data;
}

export async function fetchHealthStatus() {
  const { data } = await apiClient.get("/health");
  return data;
}

export async function fetchStations(search = "") {
  const params = search ? { search } : {};
  const { data } = await apiClient.get("/stations", { params });
  return data;
}

export async function fetchStationDetail(stationId) {
  const { data } = await apiClient.get(`/stations/${stationId}`);
  return data;
}

export async function fetchLines() {
  const { data } = await apiClient.get("/lines");
  return data;
}

export async function fetchNetwork() {
  const { data } = await apiClient.get("/network");
  return data;
}

export async function fetchRoutePlan({
  source,
  destination,
  algorithm = "astar",
  w_travel = 1.0,
  w_wait = 1.0,
  w_interchange = 6.0,
  w_distance = 0.2,
}) {
  const { data } = await apiClient.get("/routes", {
    params: { source, destination, algorithm, w_travel, w_wait, w_interchange, w_distance },
  });
  return data;
}

export async function fetchDemandAnalytics(params = {}) {
  const { data } = await apiClient.get("/demand", { params });
  return data;
}

export async function fetchPredictionOverview() {
  const { data } = await apiClient.get("/predictions");
  return data;
}

export async function fetchStationPredictions(stationId, horizonHours = 24) {
  const { data } = await apiClient.get(`/predictions/station/${stationId}`, {
    params: { horizon_hours: horizonHours },
  });
  return data;
}

export async function fetchCongestionReport(params = {}) {
  const { data } = await apiClient.get("/congestion", { params });
  return data;
}

export async function runOptimization(payload) {
  const { data } = await apiClient.post("/optimization/run", payload);
  return data;
}

export async function fetchOptimizationRuns() {
  const { data } = await apiClient.get("/optimization");
  return data;
}

export async function fetchOptimizationRunDetail(runId) {
  const { data } = await apiClient.get(`/optimization/${runId}`);
  return data;
}

export async function fetchAnalyticsSummary() {
  const { data } = await apiClient.get("/analytics/summary");
  return data;
}

export async function fetchProvenanceReport() {
  const { data } = await apiClient.get("/reports/provenance");
  return data;
}

// --- Operations Simulator ---
export async function startSimulation(payload) {
  const { data } = await apiClient.post("/simulator/start", payload);
  return data;
}

export async function pauseSimulation() {
  const { data } = await apiClient.post("/simulator/pause");
  return data;
}

export async function resumeSimulation() {
  const { data } = await apiClient.post("/simulator/resume");
  return data;
}

export async function resetSimulation() {
  const { data } = await apiClient.post("/simulator/reset");
  return data;
}

export async function fetchSimulationStatus(advance = true) {
  const { data } = await apiClient.get("/simulator/status", { params: { advance } });
  return data;
}

export async function triggerTrainDelay(trainId, delayMinutes) {
  const { data } = await apiClient.post("/simulator/delay", {
    train_id: trainId,
    delay_minutes: delayMinutes,
  });
  return data;
}

export async function triggerStationDisruption(stationId, reason) {
  const { data } = await apiClient.post("/simulator/disruption", {
    station_id: stationId,
    reason,
  });
  return data;
}

// --- What-if Scenario Lab ---
export async function createScenario(payload) {
  const { data } = await apiClient.post("/scenarios", payload);
  return data;
}

export async function fetchScenarios() {
  const { data } = await apiClient.get("/scenarios");
  return data;
}

export async function fetchScenarioDetail(scenarioId) {
  const { data } = await apiClient.get(`/scenarios/${scenarioId}`);
  return data;
}

export async function runScenario(scenarioId) {
  const { data } = await apiClient.post(`/scenarios/${scenarioId}/run`);
  return data;
}

export async function compareScenarios(scenarioIds) {
  const { data } = await apiClient.post("/scenarios/compare", {
    scenario_ids: scenarioIds,
  });
  return data;
}

export async function deleteScenario(scenarioId) {
  await apiClient.delete(`/scenarios/${scenarioId}`);
}

