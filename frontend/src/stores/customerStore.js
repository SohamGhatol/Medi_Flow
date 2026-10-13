import { create } from 'zustand';
import { STORAGE_KEYS } from '../config/storageKeys';

const readJson = (key) => {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
};

export const useCustomerStore = create((set) => ({
  token: localStorage.getItem(STORAGE_KEYS.customerToken),
  customer: readJson('customer') || readJson('customerUser'),
  cartCount: 0,

  login: ({ token, customer }) => {
    localStorage.setItem(STORAGE_KEYS.customerToken, token);
    if (customer) {
      localStorage.setItem('customer', JSON.stringify(customer));
      localStorage.setItem('customerUser', JSON.stringify(customer));
    }
    set({ token, customer: customer || null });
  },

  logout: () => {
    localStorage.removeItem(STORAGE_KEYS.customerToken);
    localStorage.removeItem('customer');
    localStorage.removeItem('customerUser');
    set({ token: null, customer: null, cartCount: 0 });
  },

  setCustomer: (customer) => {
    localStorage.setItem('customerUser', JSON.stringify(customer));
    set({ customer });
  },

  setCartCount: (cartCount) => set({ cartCount }),
}));
