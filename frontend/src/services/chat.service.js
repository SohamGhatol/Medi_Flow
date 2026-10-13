import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const chatService = {
  sendMessage: (payload) => staffApi.post('/chat/chat', payload).then(unwrap),
  query: (payload) => staffApi.post('/chat/query', payload).then(unwrap),
  getLogs: (params) => staffApi.get('/chat/logs', { params }).then(unwrap),
  getAnalytics: () => staffApi.get('/chat/analytics').then(unwrap),
  sendFeedback: (payload) => staffApi.post('/chat/training/feedback', payload).then(unwrap),
  getTrainingStatus: () => staffApi.get('/chat/training/status').then(unwrap),
  retrain: () => staffApi.post('/chat/training/retrain').then(unwrap),
};
