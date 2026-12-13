import axios from 'axios';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const ACCESS_KEY = 'bta_access_token';
const REFRESH_KEY = 'bta_refresh_token';

const authListeners = new Set();

export function onAuthEvent(listener) {
  authListeners.add(listener);
  return () => authListeners.delete(listener);
}

function emitAuthEvent(event) {
  authListeners.forEach((listener) => listener(event));
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY) || '';
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY) || '';
}

export function setTokens({ access, refresh }) {
  if (access) localStorage.setItem(ACCESS_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  emitAuthEvent({ type: 'TOKENS_UPDATED', access, refresh });
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  emitAuthEvent({ type: 'TOKENS_CLEARED' });
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

const AUTH_SKIP_REFRESH_PATHS = [
  '/api/accounts/login/',
  '/api/accounts/token/',
  '/api/accounts/token/refresh/',
  '/api/accounts/demo/login/',
  '/api/demo/login/',
];

let isRefreshing = false;
let failedQueue = [];

function processQueue(error, newAccessToken = null) {
  failedQueue.forEach((promise) => {
    if (error) {
      promise.reject(error);
    } else {
      promise.resolve(newAccessToken);
    }
  });
  failedQueue = [];
}

apiClient.interceptors.request.use(
  (config) => {
    const token = getAccessToken();
    if (token) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const statusCode = error.response?.status;
    const requestUrl = originalRequest?.url || '';

    const shouldSkip = AUTH_SKIP_REFRESH_PATHS.some((path) =>
      requestUrl.includes(path)
    );

    if (statusCode !== 401 || !originalRequest || originalRequest._retry || shouldSkip) {
      return Promise.reject(error);
    }

    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      clearTokens();
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        failedQueue.push({ resolve, reject });
      })
        .then((newToken) => {
          originalRequest.headers.Authorization = `Bearer ${newToken}`;
          return apiClient(originalRequest);
        })
        .catch((queueErr) => Promise.reject(queueErr));
    }

    originalRequest._retry = true;
    isRefreshing = true;

    try {
      const refreshResp = await axios.post(
        `${API_BASE_URL}/api/accounts/token/refresh/`,
        { refresh: refreshToken },
        { headers: { 'Content-Type': 'application/json' } }
      );
      const { access, refresh } = refreshResp.data?.data || {};
      if (!access) {
        throw new Error('Refresh response missing access token.');
      }
      setTokens({ access, refresh: refresh || refreshToken });
      processQueue(null, access);
      originalRequest.headers.Authorization = `Bearer ${access}`;
      return apiClient(originalRequest);
    } catch (refreshError) {
      processQueue(refreshError, null);
      clearTokens();
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  }
);

export const healthApi = {
  check: () => apiClient.get('/api/health/'),
};

export const authApi = {
  login: (payload) => apiClient.post('/api/accounts/token/', payload),
  refreshToken: (refresh) =>
    apiClient.post('/api/accounts/token/refresh/', { refresh }),
  logout: (refresh) => apiClient.post('/api/accounts/logout/', { refresh }),
  registerPassenger: (payload) => apiClient.post('/api/accounts/register/', payload),
  getProfile: () => apiClient.get('/api/accounts/profile/'),
  updateProfile: (payload) => apiClient.patch('/api/accounts/profile/update/', payload),
  changePassword: (payload) => apiClient.post('/api/accounts/change-password/', payload),
  getAdminUsers: () => apiClient.get('/api/accounts/admin/users/'),
};

export const operatorApi = {
  register: (payload) => apiClient.post('/api/operators/register/', payload),
  getMyProfile: () => apiClient.get('/api/operators/me/'),
  createMyProfile: (payload) => apiClient.post('/api/operators/me/', payload),
  updateMyProfile: (payload) => apiClient.patch('/api/operators/me/', payload),
  checkWorkspace: () => apiClient.get('/api/operators/workspace/'),
  listProfiles: (approvalStatus = '') =>
    apiClient.get('/api/operators/profiles/', {
      params: approvalStatus ? { approval_status: approvalStatus } : {},
    }),
  approve: (profileId) =>
    apiClient.post(`/api/operators/profiles/${profileId}/approve/`),
  reject: (profileId, reason) =>
    apiClient.post(`/api/operators/profiles/${profileId}/reject/`, { reason }),
};

export const demoApi = {
  login: (payload, internalKey) =>
    apiClient.post('/api/demo/login/', payload, {
      headers: internalKey ? { 'X-Demo-Internal-Key': internalKey } : {},
    }),
  getStatus: () => apiClient.get('/api/demo/status/'),
};

export function extractApiErrorMessage(err, fallback = 'Request failed.') {
  const data = err?.response?.data;
  if (!data) return err?.message || fallback;
  if (typeof data.message === 'string' && data.errors) {
    const firstKey = Object.keys(data.errors)[0];
    if (firstKey) {
      const val = data.errors[firstKey];
      if (Array.isArray(val) && val.length > 0) return `${firstKey}: ${val[0]}`;
      if (typeof val === 'string') return val;
    }
    return data.message;
  }
  return data.message || fallback;
}

export default apiClient;
