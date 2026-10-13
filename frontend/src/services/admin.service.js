import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const adminService = {
  getUsers: () => staffApi.get('/admin/users').then(unwrap),
  getUser: (id) => staffApi.get(`/admin/users/${id}`).then(unwrap),
  createUser: (payload) => staffApi.post('/admin/users', payload).then(unwrap),
  updateUser: (id, payload) => staffApi.put(`/admin/users/${id}`, payload).then(unwrap),
  deleteUser: (id) => staffApi.delete(`/admin/users/${id}`).then(unwrap),
  getRoles: () => staffApi.get('/admin/roles').then(unwrap),
  getCompanies: () => staffApi.get('/admin/companies').then(unwrap),
  createCompany: (payload) => staffApi.post('/admin/companies', payload).then(unwrap),
  updateCompany: (id, payload) => staffApi.put(`/admin/companies/${id}`, payload).then(unwrap),
  deleteCompany: (id) => staffApi.delete(`/admin/companies/${id}`).then(unwrap),
  getSystemLogs: (params) => staffApi.get('/admin/logs', { params }).then(unwrap),
};
