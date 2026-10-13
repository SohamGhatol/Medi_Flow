import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const authService = {
  login: (usernameOrData, password) => {
    const payload =
      typeof usernameOrData === 'object' && usernameOrData !== null
        ? usernameOrData
        : { username: usernameOrData, password };
    return staffApi.post('/auth/login', payload).then(unwrap);
  },
  register: (payload) => staffApi.post('/auth/register', payload).then(unwrap),
  getMe: () => staffApi.get('/auth/me').then(unwrap),
  getProfile: () => staffApi.get('/auth/profile').then(unwrap),
};
