import api from "./api";

export const authService = {
  login: (email, password) =>
    api.post("/api/auth/login", { email, password }).then((r) => r.data),
  employeeLogin: (identifier, password) =>
    api.post("/api/auth/employee/login", { identifier, password }).then((r) => r.data),
  managerLogin: (identifier, password) =>
    api.post("/api/auth/manager/login", { identifier, password }).then((r) => r.data),
  financeLogin: (email, password) =>
    api.post("/api/auth/finance/login", { email, password }).then((r) => r.data),
  employeeRegister: (payload) =>
    api.post("/api/auth/employee/register", payload).then((r) => r.data),
  managerRegister: (payload) =>
    api.post("/api/auth/manager/register", payload).then((r) => r.data),
  financeRegister: (payload) =>
    api.post("/api/auth/finance/register", payload).then((r) => r.data),
  logout: () => api.post("/api/auth/logout").then((r) => r.data),
  me: () => api.get("/api/auth/me").then((r) => r.data),
  updateProfile: (payload) =>
    api.put("/api/auth/profile", payload).then((r) => r.data),
  changePassword: (payload) =>
    api.post("/api/auth/change-password", payload).then((r) => r.data),
};

export const notificationService = {
  list: (unreadOnly = false) =>
    api
      .get(`/api/notifications${unreadOnly ? "?unread_only=true" : ""}`)
      .then((r) => r.data),
  unreadCount: () => api.get("/api/notifications/unread-count").then((r) => r.data),
  markRead: (id) => api.put(`/api/notifications/${id}/read`).then((r) => r.data),
  markAllRead: () => api.put("/api/notifications/read-all").then((r) => r.data),
};

export const employeeService = {
  getDashboard: () => api.get("/api/employee/dashboard").then((r) => r.data),
  getClaims: () => api.get("/api/employee/claims").then((r) => r.data),
  respondToClaim: (claimId, message) =>
    api.post(`/api/claims/${claimId}/respond`, { message }).then((r) => r.data),
};

export const managerService = {
  getDashboard: () => api.get("/api/manager/dashboard").then((r) => r.data),
  getClaims: (status = "") =>
    api.get(`/api/manager/claims${status ? `?status=${encodeURIComponent(status)}` : ""}`).then((r) => r.data),
  getClaim: (claimId) => api.get(`/api/manager/claims/${claimId}`).then((r) => r.data),
  approve: (claimId, notes = "") =>
    api.post(`/api/manager/claims/${claimId}/approve`, { notes }).then((r) => r.data),
  reject: (claimId, reason, notes = "") =>
    api.post(`/api/manager/claims/${claimId}/reject`, { reason, notes }).then((r) => r.data),
  requestInfo: (claimId, message) =>
    api.post(`/api/manager/claims/${claimId}/request-info`, { message }).then((r) => r.data),
};

export const financeManagerService = {
  listManagers: () => api.get("/api/claims/managers").then((r) => r.data),
  reassignManager: (claimId, managerId) =>
    api.put(`/api/claims/${claimId}/reassign-manager`, { manager_id: managerId }).then((r) => r.data),
};
