import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const replenishmentService = {
  getPredictions: () => staffApi.get('/inventory/replenishment').then(unwrap),
  createOrders: (suggestions) => staffApi.post('/inventory/replenishment/orders', { suggestions }).then(unwrap),
};
