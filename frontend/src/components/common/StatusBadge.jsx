import React from 'react';

const STYLES = {
  // Order statuses
  'Pending Review': 'bg-yellow-100 text-yellow-800 border-yellow-200',
  'Approved': 'bg-emerald-100 text-emerald-800 border-emerald-200',
  'Processing': 'bg-blue-100 text-blue-800 border-blue-200',
  'Out for Delivery': 'bg-indigo-100 text-indigo-800 border-indigo-200',
  'Delivered': 'bg-green-100 text-green-900 border-green-300',
  'Rejected': 'bg-rose-100 text-rose-800 border-rose-200',
  'Cancelled': 'bg-slate-200 text-slate-700 border-slate-300',
  
  // Purchase statuses
  'Pending': 'bg-amber-100 text-amber-800 border-amber-200',
  'Received': 'bg-emerald-100 text-emerald-800 border-emerald-200',
  
  // Batch statuses
  'ACTIVE': 'bg-emerald-100 text-emerald-800 border-emerald-200',
  'EXPIRED': 'bg-rose-100 text-rose-800 border-rose-200',
  'DEPLETED': 'bg-slate-100 text-slate-600 border-slate-200',
  'UNKNOWN_EXPIRY': 'bg-amber-100 text-amber-800 border-amber-200',
  
  // OCR statuses
  'SUCCESS': 'bg-emerald-100 text-emerald-800 border-emerald-200',
  'VERIFIED': 'bg-teal-100 text-teal-800 border-teal-200',
  'FAILED': 'bg-rose-100 text-rose-800 border-rose-200',
  'NOT_PROCESSED': 'bg-slate-100 text-slate-600 border-slate-200',
};

export const StatusBadge = ({ status, className = '' }) => {
  const style = STYLES[status] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style} ${className}`}>
      {status || 'Unknown'}
    </span>
  );
};

export default StatusBadge;
