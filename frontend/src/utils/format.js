const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
export const formatCurrency = (n) => inr.format(Number(n || 0));
export const formatDate = (d) => (d ? new Date(d).toLocaleDateString('en-IN') : '-');
export const formatDateTime = (d) => (d ? new Date(d).toLocaleString('en-IN') : '-');
