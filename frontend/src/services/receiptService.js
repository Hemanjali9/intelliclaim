import api from "./api";

export const receiptService = {
  upload: (files, onProgress) => {
    const formData = new FormData();
    files.forEach((f) => formData.append("files", f));
    return api
      .post("/api/receipts/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        },
      })
      .then((r) => r.data);
  },
  extract: (receiptId, payload = {}) =>
    api.post(`/api/receipts/${receiptId}/extract`, payload).then((r) => r.data),
  correct: (receiptId, payload) =>
    api.put(`/api/receipts/${receiptId}/correct`, payload).then((r) => r.data),
};
