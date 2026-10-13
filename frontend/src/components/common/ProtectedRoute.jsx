import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../stores/authStore';
import { useCustomerStore } from '../../stores/customerStore';

export const StaffRoute = ({ roles }) => {
  const token = useAuthStore((s) => s.token);
  const user = useAuthStore((s) => s.user);
  const location = useLocation();

  if (!token) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  if (roles && !roles.includes(user?.role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return <Outlet />;
};

export const CustomerRoute = () => {
  const token = useCustomerStore((s) => s.token);
  const location = useLocation();

  if (!token) {
    return <Navigate to="/customer/login" state={{ from: location }} replace />;
  }
  return <Outlet />;
};
