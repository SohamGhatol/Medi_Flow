import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const medicineService = {
  list: (params) => staffApi.get('/medicines/', { params }).then(unwrap),
  get: (id) => staffApi.get(`/medicines/${id}`).then(unwrap),
  create: (payload) => staffApi.post('/medicines/', payload).then(unwrap),
  update: (id, payload) => staffApi.put(`/medicines/${id}`, payload).then(unwrap),
  remove: (id) => staffApi.delete(`/medicines/${id}`).then(unwrap),
  getCompanies: () => staffApi.get('/medicines/companies').then(unwrap),
  createCompany: (payload) => staffApi.post('/medicines/companies', payload).then(unwrap),
  uploadImage: (id, formData) =>
    staffApi
      .post(`/medicines/${id}/image`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then(unwrap),
  addBatch: (id, payload) => staffApi.post(`/medicines/${id}/batches`, payload).then(unwrap),
  getBatches: (id) => staffApi.get(`/medicines/${id}/batches`).then(unwrap),
};
