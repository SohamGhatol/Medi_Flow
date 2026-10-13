import { customerApi } from './clients';
import { unwrap } from './unwrap';

export const customerAuthService = {
  login: (emailOrData, password) => {
    const payload =
      typeof emailOrData === 'object' && emailOrData !== null
        ? emailOrData
        : { email: emailOrData, password };
    return customerApi.post('/customer/login', payload).then(unwrap);
  },
  register: (payload) => customerApi.post('/customer/register', payload).then(unwrap),
  getProfile: () => customerApi.get('/customer/profile').then(unwrap),
  updateProfile: (payload) => customerApi.put('/customer/profile', payload).then(unwrap),
  changePassword: (payload) => customerApi.post('/customer/change-password', payload).then(unwrap),
  forgotPassword: (email) => customerApi.post('/customer/forgot-password', { email }).then(unwrap),
  resetPassword: (payload) => customerApi.post('/customer/reset-password', payload).then(unwrap),
};
