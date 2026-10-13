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

export const useAuthStore = create((set) => ({
  token: localStorage.getItem(STORAGE_KEYS.staffToken),
  user: readJson(STORAGE_KEYS.staffUser),

  login: ({ token, user }) => {
    localStorage.setItem(STORAGE_KEYS.staffToken, token);
    localStorage.setItem(STORAGE_KEYS.staffUser, JSON.stringify(user));
    set({ token, user });
  },

  logout: () => {
    localStorage.removeItem(STORAGE_KEYS.staffToken);
    localStorage.removeItem(STORAGE_KEYS.staffUser);
    set({ token: null, user: null });
  },

  setUser: (user) => {
    localStorage.setItem(STORAGE_KEYS.staffUser, JSON.stringify(user));
    set({ user });
  },
}));

export const selectIsAdmin = (s) => s.user?.role === 'Admin';
export const selectIsManager = (s) => s.user?.role === 'Manager' || s.user?.role === 'Admin';
