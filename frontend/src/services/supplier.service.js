import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const supplierService = {
  list: (params) => staffApi.get('/suppliers', { params }).then(unwrap),
  get: (id) => staffApi.get(`/suppliers/${id}`).then(unwrap),
  create: (payload) => staffApi.post('/suppliers', payload).then(unwrap),
  update: (id, payload) => staffApi.put(`/suppliers/${id}`, payload).then(unwrap),
  remove: (id) => staffApi.delete(`/suppliers/${id}`).then(unwrap),
};
