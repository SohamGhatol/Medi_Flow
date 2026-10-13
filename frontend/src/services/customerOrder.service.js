import { customerApi } from './clients';
import { unwrap } from './unwrap';

export const customerOrderService = {
  validateCheckout: () => customerApi.post('/customer/checkout/validate').then(unwrap),
  placeOrder: (formDataOrJson) => {
    const isFormData = typeof FormData !== 'undefined' && formDataOrJson instanceof FormData;
    const headers = isFormData ? { 'Content-Type': 'multipart/form-data' } : {};
    return customerApi.post('/customer/orders/place', formDataOrJson, { headers }).then(unwrap);
  },
  place: (formDataOrJson) => customerOrderService.placeOrder(formDataOrJson),
  getOrders: () => customerApi.get('/customer/orders').then(unwrap),
  getAll: () => customerOrderService.getOrders(),
  getOrderDetails: (orderId) => customerApi.get(`/customer/orders/${orderId}`).then(unwrap),
  getById: (orderId) => customerOrderService.getOrderDetails(orderId),
  getOcrResults: (orderId) => customerApi.get(`/customer/orders/${orderId}/ocr`).then(unwrap),
  getOcr: (orderId) => customerOrderService.getOcrResults(orderId),
  trackOrder: (orderId) => customerApi.get(`/customer/orders/${orderId}/track`).then(unwrap),
  track: (orderId) => customerOrderService.trackOrder(orderId),
  cancelOrder: (orderId) => customerApi.post(`/customer/orders/${orderId}/cancel`).then(unwrap),
  cancel: (orderId) => customerOrderService.cancelOrder(orderId),
  getPrescriptionBlob: (id, pageIndex = 0) => customerApi.get(`/prescriptions/${id}/pages/${pageIndex}`, { responseType: 'blob' }).then((res) => res.data),
};
