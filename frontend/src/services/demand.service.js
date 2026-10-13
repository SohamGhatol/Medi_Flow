import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const demandService = {
  getHeatmap: (params) => staffApi.get('/demand/heatmap', { params }).then(unwrap),
  getRanking: (params) => staffApi.get('/demand/ranking', { params }).then(unwrap),
  getTrend: (params) => staffApi.get('/demand/trend', { params }).then(unwrap),
  getMovingAverage: (params) => staffApi.get('/demand/moving-average', { params }).then(unwrap),
  getSeasonal: (params) => staffApi.get('/demand/seasonal', { params }).then(unwrap),
  getOverview: (params) => staffApi.get('/demand/overview', { params }).then(unwrap),
};
