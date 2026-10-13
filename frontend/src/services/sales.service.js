import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const salesService = {
  list: (params) => staffApi.get('/sales/', { params }).then(unwrap),
  get: (id) => staffApi.get(`/sales/${id}`).then(unwrap),
  create: (payload) => staffApi.post('/sales/', payload).then(unwrap),
  getInvoice: (id) => staffApi.get(`/sales/invoice/${id}`).then(unwrap),
};
