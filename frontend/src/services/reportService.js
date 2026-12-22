import api from "./api";

export const reportService = {
  getEmployees: () => api.get("/api/reports/employees").then((r) => r.data),
  getCategories: () => api.get("/api/reports/categories").then((r) => r.data),
  getViolations: () => api.get("/api/reports/violations").then((r) => r.data),
  exportCsvUrl: () => `${api.defaults.baseURL || ""}/api/reports/export/csv`,
  exportPdfUrl: () => `${api.defaults.baseURL || ""}/api/reports/export/pdf`,
  getSettings: () => api.get("/api/settings").then((r) => r.data),
  updateSettings: (payload) => api.put("/api/settings", payload).then((r) => r.data),
};
