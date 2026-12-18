/**
 * Centralized API service for communicating with the FastAPI backend.
 * Uses VITE_API_BASE_URL or falls back to http://127.0.0.1:8000/api.
 */

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api"
).replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status = 0, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

async function request(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const config = {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  };

  let response;
  try {
    response = await fetch(url, config);
  } catch (networkErr) {
    throw new ApiError(
      `Network error: Unable to reach backend at ${API_BASE_URL}. Ensure FastAPI is running.`,
      0,
      networkErr
    );
  }

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    payload = await response.json().catch(() => null);
  }

  if (!response.ok) {
    const detail =
      payload?.detail ||
      payload?.message ||
      `Request failed with HTTP ${response.status}`;
    throw new ApiError(detail, response.status, payload);
  }

  return payload;
}

export const apiClient = {
  get: (path) => request(path, { method: "GET" }),
  post: (path, body) =>
    request(path, { method: "POST", body: JSON.stringify(body) }),
  put: (path, body) =>
    request(path, { method: "PUT", body: JSON.stringify(body) }),
  del: (path) => request(path, { method: "DELETE" }),
};

// --- Implemented Backend Endpoints ---

export async function checkHealth() {
  return apiClient.get("/health");
}

export async function listProducts(skip = 0, limit = 100) {
  return apiClient.get(`/products/?skip=${skip}&limit=${limit}`);
}

export async function getProduct(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/products/${productId}`);
}

export async function searchProducts(query, platforms = "") {
  if (!query || query.trim().length < 2) {
    throw new ApiError("Search query must be at least 2 characters", 400);
  }
  const params = new URLSearchParams({ q: query.trim() });
  if (platforms) {
    params.set("platforms", platforms);
  }
  return apiClient.get(`/products/search?${params.toString()}`);
}

export async function compareProductPrices(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/comparison/${productId}`);
}

export async function getPriceHistory(productId, limit = 200) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/comparison/${productId}/history?limit=${limit}`);
}

// --- Product CRUD & Analytics Endpoints ---

export async function createProduct(data) {
  if (!data?.name || data.name.trim().length < 2) {
    throw new ApiError("Product name must be at least 2 characters", 400);
  }
  return apiClient.post("/products/", data);
}

export async function updateProduct(productId, data) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.put(`/products/${productId}`, data);
}

export async function deleteProduct(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.del(`/products/${productId}`);
}

export async function getProductPriceStats(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/products/${productId}/price-stats`);
}

export async function getDashboardAnalytics() {
  return apiClient.get("/analytics/dashboard");
}

export async function getPlatformAnalytics() {
  return apiClient.get("/analytics/platforms");
}

export async function getEdaSummary() {
  return apiClient.get("/analytics/eda");
}

export async function getMovingAverages(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/analytics/products/${productId}/moving-averages`);
}

export async function getPriceVolatility(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/analytics/products/${productId}/volatility`);
}

export async function getPriceAnomalies(productId) {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(`/analytics/products/${productId}/anomalies`);
}

export async function getPricePrediction(productId, horizon = 7, model = "auto") {
  if (!productId) throw new ApiError("Product ID is required", 400);
  return apiClient.get(
    `/analytics/products/${productId}/prediction?horizon=${horizon}&model=${model}`
  );
}

export async function getNotificationConfigStatus() {
  return apiClient.get("/notifications/config-status");
}

export async function sendTestEmail(recipientEmail) {
  return apiClient.post("/notifications/test", { recipient_email: recipientEmail });
}

export async function listNotifications() {
  return apiClient.get("/notifications/");
}

export async function retryNotification(notificationId) {
  return apiClient.post(`/notifications/${notificationId}/retry`, {});
}
