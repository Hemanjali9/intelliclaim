import api from "./api";

export const policyService = {
  list: () => api.get("/api/policies").then((r) => r.data),
  create: (payload) => api.post("/api/policies", payload).then((r) => r.data),
  update: (policyId, payload) => api.put(`/api/policies/${policyId}`, payload).then((r) => r.data),
  remove: (policyId) => api.delete(`/api/policies/${policyId}`).then((r) => r.data),
  versions: () => api.get("/api/policies/versions").then((r) => r.data),
  resetDefaults: () => api.post("/api/policies/reset").then((r) => r.data),
  reAuditAll: () => api.post("/api/policies/re-audit-all").then((r) => r.data),
};
