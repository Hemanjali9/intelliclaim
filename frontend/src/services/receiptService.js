import api from "./api";

export const receiptService = {
  upload: (files, onProgress, options = {}) => {
    const formData = new FormData();
    Array.from(files || []).forEach((f) => formData.append("files", f));
    if (options.claimId != null) formData.append("claim_id", String(options.claimId));
    if (options.langHint) formData.append("lang_hint", options.langHint);
    if (options.employeeNote) formData.append("employee_note", options.employeeNote);
    if (options.autoExtract !== undefined) {
      formData.append("auto_extract", options.autoExtract ? "true" : "false");
    }

    // Do NOT set Content-Type manually: the browser adds the multipart boundary automatically.
    return api
      .post("/api/receipts/upload", formData, {
        timeout: 180000,
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      })
      .then((r) => r.data);
  },
  extract: (receiptId, payload = {}) =>
    api
      .post(`/api/receipts/${receiptId}/extract`, payload, { timeout: 180000 })
      .then((r) => r.data),
  correct: (receiptId, payload) =>
    api.put(`/api/receipts/${receiptId}/correct`, payload).then((r) => r.data),
};
