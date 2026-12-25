import axios from "axios";

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
const TOKEN_KEY = "intelliclaim_access_token";
const REFRESH_KEY = "intelliclaim_refresh_token";

export const getStoredToken = () =>
  localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY) || "";

export const getStoredRefreshToken = () =>
  localStorage.getItem(REFRESH_KEY) || sessionStorage.getItem(REFRESH_KEY) || "";

export const setStoredTokens = (accessToken, refreshToken, remember = true) => {
  const store = remember ? localStorage : sessionStorage;
  const other = remember ? sessionStorage : localStorage;
  other.removeItem(TOKEN_KEY);
  other.removeItem(REFRESH_KEY);
  if (accessToken) store.setItem(TOKEN_KEY, accessToken);
  if (refreshToken) store.setItem(REFRESH_KEY, refreshToken);
};

export const clearStoredTokens = () => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
};

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Never manually force Content-Type on FormData; browser must set multipart boundary.
  if (typeof FormData !== "undefined" && config.data instanceof FormData && config.headers) {
    delete config.headers["Content-Type"];
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const method = (error?.config?.method || "GET").toUpperCase();
    const url = error?.config?.url || "";
    const op = url ? `${method} ${url}` : method;
    const status = error?.response?.status;
    const isTimeout =
      error?.code === "ECONNABORTED" ||
      String(error?.message || "").toLowerCase().includes("timeout");
    const isNetwork = !error?.response && !isTimeout;
    const backendMsg =
      typeof error?.response?.data === "object" && error?.response?.data?.error
        ? error.response.data.error
        : null;

    if (status === 401 && !url.includes("/api/auth/login")) {
      clearStoredTokens();
      window.dispatchEvent(
        new CustomEvent("intelliclaim:unauthorized", {
          detail: { message: backendMsg || "Session expired. Please log in again." },
        })
      );
    }

    const targetLabel = API_BASE_URL || "the API server (via dev proxy)";
    let message;
    if (isTimeout) {
      message = `Request timed out during ${op}. Receipt OCR/AI processing is taking longer than expected — please retry.`;
    } else if (isNetwork) {
      message = `Cannot reach ${targetLabel} during ${op}. Ensure the Flask backend is running and CORS allows this origin.`;
    } else if (backendMsg) {
      message = backendMsg;
    } else if (status === 500) {
      message = `Backend server error (HTTP 500) during ${op}. Please check backend logs and retry.`;
    } else if (status === 502 || status === 503 || status === 504) {
      message = `Backend service unavailable (HTTP ${status}) during ${op}. Please ensure the Flask backend is running.`;
    } else {
      message = error?.message || "Server error occurred.";
    }

    const wrapped = new Error(message);
    wrapped.status = status;
    wrapped.operation = op;
    wrapped.isTimeout = isTimeout;
    wrapped.isNetwork = isNetwork;
    return Promise.reject(wrapped);
  }
);

export const getReceiptFileUrl = (receiptId) => {
  const token = getStoredToken();
  const base = `${API_BASE_URL}/api/receipts/${receiptId}/file`;
  return token ? `${base}?token=${encodeURIComponent(token)}` : base;
};

export default api;
