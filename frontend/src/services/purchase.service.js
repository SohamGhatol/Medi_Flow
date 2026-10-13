import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const purchaseService = {
  list: (params) => staffApi.get('/purchase/', { params }).then(unwrap),
  get: (id) => staffApi.get(`/purchase/${id}`).then(unwrap),
  create: (payload) => staffApi.post('/purchase/', payload).then(unwrap),
  updateStatus: (id, payload) => staffApi.put(`/purchase/${id}/status`, payload).then(unwrap),
};
