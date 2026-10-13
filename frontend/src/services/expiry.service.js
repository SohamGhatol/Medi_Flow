import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const expiryService = {
  getAlerts: () => staffApi.get('/inventory/expiry/alerts').then(unwrap),
};
