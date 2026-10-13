import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const deadStockService = {
  analyze: (days = 90) => staffApi.get('/inventory/dead-stock', { params: { days } }).then(unwrap),
  getReport: () => staffApi.get('/reports/dead-stock').then(unwrap),
};
