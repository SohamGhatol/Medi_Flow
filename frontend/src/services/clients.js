import { createHttpClient } from './httpClient';
import { useAuthStore } from '../stores/authStore';
import { useCustomerStore } from '../stores/customerStore';

export const staffApi = createHttpClient({
  getToken: () => useAuthStore.getState().token,
  onUnauthorized: () => useAuthStore.getState().logout(),
});

export const customerApi = createHttpClient({
  getToken: () => useCustomerStore.getState().token,
  onUnauthorized: () => useCustomerStore.getState().logout(),
});
