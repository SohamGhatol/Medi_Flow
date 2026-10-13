import React, { createContext, useContext } from 'react';
import { useAuthStore } from '../stores/authStore';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const user = useAuthStore((s) => s.user);
  const token = useAuthStore((s) => s.token);
  const storeLogin = useAuthStore((s) => s.login);
  const storeLogout = useAuthStore((s) => s.logout);

  const login = (userData, authToken) => {
    storeLogin({ token: authToken, user: userData });
  };

  const logout = () => {
    storeLogout();
  };

  const value = {
    user,
    token,
    login,
    logout,
    loading: false
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
export default AuthContext;