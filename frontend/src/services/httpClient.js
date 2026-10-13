import axios from 'axios';
import { ENV } from '../config/env';

export class ApiError extends Error {
  constructor(message, { status, code, details } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

// Accepts the new {error:{code,message}} shape AND legacy {error:'...'} / {message:'...'}
const normalizeError = (err) => {
  if (!err.response) {
    return new ApiError('Network error. Check your connection.', { code: 'network_error' });
  }
  const { status, data } = err.response;
  const message =
    data?.error?.message ||
    (typeof data?.error === 'string' ? data.error : null) ||
    data?.message ||
    'Something went wrong';
  return new ApiError(message, { status, code: data?.error?.code, details: data?.error?.details });
};

export const createHttpClient = ({ getToken, onUnauthorized } = {}) => {
  const client = axios.create({ baseURL: ENV.API_BASE_URL, timeout: 15000 });

  client.interceptors.request.use((config) => {
    const token = getToken ? getToken() : null;
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  client.interceptors.response.use(
    (res) => res,
    (err) => {
      const apiError = normalizeError(err);
      if (apiError.status === 401 && onUnauthorized) {
        onUnauthorized();
      }
      return Promise.reject(apiError);
    }
  );

  return client;
};
