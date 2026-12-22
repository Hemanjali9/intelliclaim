import api from "./api";

export const claimsService = {
  list: (params) => api.get("/api/claims", { params }).then((r) => r.data),
  getById: (id) => api.get(`/api/claims/${id}`).then((r) => r.data),
  create: (payload) => api.post("/api/claims", payload).then((r) => r.data),
  update: (id, payload) => api.put(`/api/claims/${id}`, payload).then((r) => r.data),
  remove: (id) => api.delete(`/api/claims/${id}`).then((r) => r.data),
  getMasterData: () => api.get("/api/claims/employees").then((r) => r.data),
};
