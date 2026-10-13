import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { StaffRoute, CustomerRoute } from '../components/common/ProtectedRoute';
import { useAuthStore } from '../stores/authStore';
import { useCustomerStore } from '../stores/customerStore';

describe('ProtectedRoute components', () => {
  beforeEach(() => {
    useAuthStore.setState({ token: null, user: null });
    useCustomerStore.setState({ token: null, customer: null });
    localStorage.clear();
  });

  describe('StaffRoute', () => {
    it('redirects unauthenticated staff to /login', () => {
      render(
        <MemoryRouter initialEntries={['/admin/dashboard']}>
          <Routes>
            <Route path="/login" element={<div>Login Page</div>} />
            <Route element={<StaffRoute />}>
              <Route path="/admin/dashboard" element={<div>Protected Dashboard</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      );

      expect(screen.getByText('Login Page')).toBeInTheDocument();
      expect(screen.queryByText('Protected Dashboard')).not.toBeInTheDocument();
    });

    it('redirects authenticated staff with insufficient role to /dashboard', () => {
      useAuthStore.setState({
        token: 'valid-staff-jwt',
        user: { username: 'cashier1', role: 'Staff' },
      });

      render(
        <MemoryRouter initialEntries={['/admin/users']}>
          <Routes>
            <Route path="/dashboard" element={<div>General Dashboard</div>} />
            <Route element={<StaffRoute roles={['Admin']} />}>
              <Route path="/admin/users" element={<div>Admin Only Users</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      );

      expect(screen.getByText('General Dashboard')).toBeInTheDocument();
      expect(screen.queryByText('Admin Only Users')).not.toBeInTheDocument();
    });

    it('renders child outlet when staff has authorized role', () => {
      useAuthStore.setState({
        token: 'valid-admin-jwt',
        user: { username: 'superadmin', role: 'Admin' },
      });

      render(
        <MemoryRouter initialEntries={['/admin/settings']}>
          <Routes>
            <Route element={<StaffRoute roles={['Admin']} />}>
              <Route path="/admin/settings" element={<div>Admin Settings Content</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      );

      expect(screen.getByText('Admin Settings Content')).toBeInTheDocument();
    });
  });

  describe('CustomerRoute', () => {
    it('redirects unauthenticated customer to /customer/login', () => {
      render(
        <MemoryRouter initialEntries={['/customer/orders']}>
          <Routes>
            <Route path="/customer/login" element={<div>Customer Login Page</div>} />
            <Route element={<CustomerRoute />}>
              <Route path="/customer/orders" element={<div>Customer Orders</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      );

      expect(screen.getByText('Customer Login Page')).toBeInTheDocument();
      expect(screen.queryByText('Customer Orders')).not.toBeInTheDocument();
    });

    it('renders customer outlet when customer is authenticated', () => {
      useCustomerStore.setState({
        token: 'valid-customer-jwt',
        customer: { customer_id: 1, name: 'Alice' },
      });

      render(
        <MemoryRouter initialEntries={['/customer/orders']}>
          <Routes>
            <Route element={<CustomerRoute />}>
              <Route path="/customer/orders" element={<div>Customer Orders List</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      );

      expect(screen.getByText('Customer Orders List')).toBeInTheDocument();
    });
  });
});
