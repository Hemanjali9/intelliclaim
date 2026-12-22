import api from "./api";

export const auditService = {
  runAudit: (claimId) => api.post(`/api/claims/${claimId}/audit`).then((r) => r.data),
  reAudit: (claimId) => api.post(`/api/claims/${claimId}/re-audit`).then((r) => r.data),
  approve: (claimId, payload) => api.post(`/api/claims/${claimId}/approve`, payload).then((r) => r.data),
  reject: (claimId, payload) => api.post(`/api/claims/${claimId}/reject`, payload).then((r) => r.data),
  requestInfo: (claimId, payload) => api.post(`/api/claims/${claimId}/request-info`, payload).then((r) => r.data),
  addNote: (claimId, payload) => api.post(`/api/claims/${claimId}/notes`, payload).then((r) => r.data),
};
