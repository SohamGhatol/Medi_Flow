import { customerApi } from './clients';
import { unwrap } from './unwrap';

export const cartService = {
  getCart: () => customerApi.get('/customer/cart').then(unwrap),
  get: () => customerApi.get('/customer/cart').then(unwrap),
  addToCart: (payload) => customerApi.post('/customer/cart/add', payload).then(unwrap),
  add: (payload) => customerApi.post('/customer/cart/add', payload).then(unwrap),
  updateQuantity: (cartItemId, quantity) =>
    customerApi.put(`/customer/cart/update/${cartItemId}`, typeof quantity === 'object' ? quantity : { quantity }).then(unwrap),
  update: (cartItemId, quantity) =>
    customerApi.put(`/customer/cart/update/${cartItemId}`, typeof quantity === 'object' ? quantity : { quantity }).then(unwrap),
  removeItem: (cartItemId) => customerApi.delete(`/customer/cart/remove/${cartItemId}`).then(unwrap),
  remove: (cartItemId) => customerApi.delete(`/customer/cart/remove/${cartItemId}`).then(unwrap),
  clearCart: () => customerApi.delete('/customer/cart/clear').then(unwrap),
  clear: () => customerApi.delete('/customer/cart/clear').then(unwrap),
  getCount: () => customerApi.get('/customer/cart/count').then(unwrap),
};
