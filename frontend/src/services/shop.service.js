import { customerApi } from './clients';
import { unwrap } from './unwrap';

export const shopService = {
  getProducts: (params) => customerApi.get('/shop/products', { params }).then(unwrap),
  getProduct: (id) => customerApi.get(`/shop/products/${id}`).then(unwrap),
  getAll: (params) => customerApi.get('/shop/products', { params }).then(unwrap),
  getById: (id) => customerApi.get(`/shop/products/${id}`).then(unwrap),
  getFeatured: () => customerApi.get('/shop/products/featured').then(unwrap),
  getCategories: () => customerApi.get('/shop/categories').then(unwrap),
  searchSuggestions: (query) =>
    customerApi.get('/shop/search-suggestions', { params: { q: query } }).then(unwrap),
  checkAvailability: (items) =>
    customerApi.post('/shop/check-availability', { items }).then(unwrap),
};
