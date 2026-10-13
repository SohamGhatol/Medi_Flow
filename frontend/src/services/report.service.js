import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const reportService = {
  getDashboard: (params) => staffApi.get('/reports/dashboard', { params }).then(unwrap),
  getSalesSummary: (params) => staffApi.get('/reports/sales-summary', { params }).then(unwrap),
  getTopMedicines: (params) => staffApi.get('/reports/top-medicines', { params }).then(unwrap),
  getExpiryList: () => staffApi.get('/reports/expiry-list').then(unwrap),
  getDeadStock: () => staffApi.get('/reports/dead-stock').then(unwrap),
  exportTable: (table) => staffApi.get(`/reports/export/${table}`).then(unwrap),
};
