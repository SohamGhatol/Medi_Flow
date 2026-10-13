export const QK = Object.freeze({
  medicines: (f) => ['medicines', f],
  orders: (f) => ['staff-orders', f],
  order: (id) => ['order', id],
  customerOrders: ['customer-orders'],
  cart: ['customer-cart'],
  suppliers: ['suppliers'],
  expiry: ['expiry-alerts'],
  deadStock: (d) => ['dead-stock', d],
  replenishment: ['replenishment'],
});

export default QK;
