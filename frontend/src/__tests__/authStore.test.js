import { useAuthStore, selectIsAdmin, selectIsManager } from '../stores/authStore';
import { useCustomerStore } from '../stores/customerStore';
import { STORAGE_KEYS } from '../config/storageKeys';

describe('Auth stores unit tests', () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.setState({ token: null, user: null });
    useCustomerStore.setState({ token: null, customer: null, cartCount: 0 });
  });

  describe('useAuthStore', () => {
    it('handles staff login and localStorage persistence', () => {
      const user = { user_id: 1, username: 'admin', role: 'Admin' };
      useAuthStore.getState().login({ token: 'jwt-staff-xyz', user });

      const state = useAuthStore.getState();
      expect(state.token).toBe('jwt-staff-xyz');
      expect(state.user).toEqual(user);
      expect(localStorage.getItem(STORAGE_KEYS.staffToken)).toBe('jwt-staff-xyz');
      expect(JSON.parse(localStorage.getItem(STORAGE_KEYS.staffUser))).toEqual(user);
    });

    it('handles staff logout and storage cleanup', () => {
      useAuthStore.getState().login({
        token: 'token-to-clear',
        user: { username: 'cashier', role: 'Staff' },
      });
      useAuthStore.getState().logout();

      const state = useAuthStore.getState();
      expect(state.token).toBeNull();
      expect(state.user).toBeNull();
      expect(localStorage.getItem(STORAGE_KEYS.staffToken)).toBeNull();
      expect(localStorage.getItem(STORAGE_KEYS.staffUser)).toBeNull();
    });

    it('correctly calculates role selectors', () => {
      expect(selectIsAdmin({ user: { role: 'Admin' } })).toBe(true);
      expect(selectIsAdmin({ user: { role: 'Staff' } })).toBe(false);

      expect(selectIsManager({ user: { role: 'Manager' } })).toBe(true);
      expect(selectIsManager({ user: { role: 'Admin' } })).toBe(true);
      expect(selectIsManager({ user: { role: 'Staff' } })).toBe(false);
    });
  });

  describe('useCustomerStore', () => {
    it('handles customer login and persistence', () => {
      const customer = { customer_id: 10, name: 'Alice Smith', email: 'alice@test.com' };
      useCustomerStore.getState().login({ token: 'jwt-cust-123', customer });

      const state = useCustomerStore.getState();
      expect(state.token).toBe('jwt-cust-123');
      expect(state.customer).toEqual(customer);
      expect(localStorage.getItem(STORAGE_KEYS.customerToken)).toBe('jwt-cust-123');
    });

    it('handles customer logout and cart count updates', () => {
      useCustomerStore.getState().login({
        token: 'cust-token',
        customer: { name: 'Bob' },
      });
      useCustomerStore.getState().setCartCount(5);
      expect(useCustomerStore.getState().cartCount).toBe(5);

      useCustomerStore.getState().logout();
      const state = useCustomerStore.getState();
      expect(state.token).toBeNull();
      expect(state.customer).toBeNull();
      expect(state.cartCount).toBe(0);
      expect(localStorage.getItem(STORAGE_KEYS.customerToken)).toBeNull();
    });
  });
});
