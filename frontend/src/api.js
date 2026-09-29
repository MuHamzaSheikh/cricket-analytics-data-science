const API_BASE = import.meta.env.VITE_API_BASE || "/api";

async function request(path) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`);
  } catch (error) {
    throw new Error("Unable to reach the Python API. Start FastAPI and keep it running while using the React app.");
  }
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

export const api = {
  health: () => request("/health"),
  meta: () => request("/meta"),
  dashboard: () => request("/dashboard"),
  predictOptions: (format = "ODI") => request(`/predict/options?format=${encodeURIComponent(format)}`),
  predict: async (payload) => {
    let response;
    try {
      response = await fetch(`${API_BASE}/predict`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
    } catch (error) {
      throw new Error("Unable to reach the Python API. Start FastAPI and keep it running while using the React app.");
    }
    if (!response.ok) {
      throw new Error(`Request failed: ${response.status}`);
    }
    return response.json();
  },
  teams: ({ format = "All", query = "" } = {}) =>
    request(`/teams?format=${encodeURIComponent(format)}&query=${encodeURIComponent(query)}`),
  teamProfile: (teamName, format = "All") =>
    request(`/teams/${encodeURIComponent(teamName)}?format=${encodeURIComponent(format)}`),
  players: ({ format = "All", country = "All", query = "" } = {}) =>
    request(
      `/players?format=${encodeURIComponent(format)}&country=${encodeURIComponent(country)}&query=${encodeURIComponent(query)}`
    ),
  playerProfile: (playerName, format = "All") =>
    request(`/players/${encodeURIComponent(playerName)}?format=${encodeURIComponent(format)}`),
  modelComparison: () => request("/model/comparison"),
  modelExplain: (format = "ODI", teamA = "India", teamB = "Australia") =>
    request(`/model/explain?format=${encodeURIComponent(format)}&team_a=${encodeURIComponent(teamA)}&team_b=${encodeURIComponent(teamB)}`),
  modelDrift: () => request("/model/drift"),
  modelExperiments: () => request("/model/experiments"),
  predictLive: async (payload) => {
    let response;
    try {
      response = await fetch(`${API_BASE}/predict/live`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
    } catch (error) {
      throw new Error("Unable to reach Python API for live prediction.");
    }
    if (!response.ok) {
      throw new Error(`Request failed: ${response.status}`);
    }
    return response.json();
  }
};
