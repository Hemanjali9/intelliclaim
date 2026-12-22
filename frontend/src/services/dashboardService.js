import api from "./api";

export const dashboardService = {
  getSummary: () => api.get("/api/dashboard/summary").then((r) => r.data),
  getCharts: () => api.get("/api/dashboard/charts").then((r) => r.data),
  getRecentClaims: () => api.get("/api/dashboard/recent-claims").then((r) => r.data),
};
