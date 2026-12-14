import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const staffOrderService = {
  list: (params) => staffApi.get('/staff/online-orders', { params }).then(unwrap),
  get: (id) => staffApi.get(`/staff/online-orders/${id}`).then(unwrap),
  updateStatus: (id, payload) => staffApi.put(`/staff/online-orders/${id}/status`, payload).then(unwrap),
  reviewPrescription: (id, payload) => staffApi.post(`/staff/online-orders/${id}/review-prescription`, payload).then(unwrap),
  getOcr: (id) => staffApi.get(`/staff/online-orders/${id}/ocr`).then(unwrap),
  rescanOcr: (id) => staffApi.post(`/staff/online-orders/${id}/ocr/rescan`).then(unwrap),
  confirmOcr: (id) => staffApi.post(`/staff/online-orders/${id}/ocr/confirm`).then(unwrap),
  addNote: (id, payload) => staffApi.post(`/staff/online-orders/${id}/add-note`, payload).then(unwrap),
  getStats: () => staffApi.get('/staff/online-orders/stats').then(unwrap),
  regenerateOtp: (id) => staffApi.post(`/staff/online-orders/${id}/regenerate-otp`).then(unwrap),
  getPrescriptionBlob: (id, pageIndex = 0) => staffApi.get(`/prescriptions/${id}/pages/${pageIndex}`, { responseType: 'blob' }).then((res) => res.data),
};
