import React, { useState, useEffect } from 'react';
import { staffOrderService } from '../services/staffOrder.service';
import { useAlert } from '../context/AlertContext';
import StaffNavbar from './common/StaffNavbar';
import StatusBadge from './common/StatusBadge';
import { getUploadUrl } from '../config/env';

const OnlineOrders = () => {
  const { showAlert, showPrompt } = useAlert();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [actionLoading, setActionLoading] = useState(null);
  
  // OCR state
  const [ocrData, setOcrData] = useState(null);
  const [ocrLoading, setOcrLoading] = useState(false);
  
  // Inline editing state
  const [editingOrderId, setEditingOrderId] = useState(null);
  const [inlineStatus, setInlineStatus] = useState('');
  const [customStatus, setCustomStatus] = useState(''); // tracks order_id during async actions
  const [searchQuery, setSearchQuery] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [otpErrorModal, setOtpErrorModal] = useState(null);
  
  // Debounce search
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchQuery);
    }, 500);
    return () => clearTimeout(timer);
  }, [searchQuery]);
  
  const [dateFilter, setDateFilter] = useState(() => {
    const today = new Date().toISOString().split('T')[0];
    return { start: today, end: today };
  });

  const [prescriptionPageIndex, setPrescriptionPageIndex] = useState(0);
  const [prescriptionBlobUrl, setPrescriptionBlobUrl] = useState(null);

  useEffect(() => {
    let currentObjectUrl = null;
    let isCancelled = false;

    if (selectedOrder && selectedOrder.prescription_uploaded) {
      staffOrderService.getPrescriptionBlob(selectedOrder.order_id, prescriptionPageIndex)
        .then((blobOrResponse) => {
          if (isCancelled) return;
          const blob = (blobOrResponse instanceof Blob)
            ? blobOrResponse
            : (blobOrResponse?.data instanceof Blob ? blobOrResponse.data : null);

          if (blob) {
            currentObjectUrl = URL.createObjectURL(blob);
            setPrescriptionBlobUrl(currentObjectUrl);
          } else {
            setPrescriptionBlobUrl(null);
          }
        })
        .catch(() => {
          if (!isCancelled) {
            setPrescriptionBlobUrl(null);
          }
        });
    } else {
      setPrescriptionBlobUrl(null);
    }

    return () => {
      isCancelled = true;
      if (currentObjectUrl) {
        URL.revokeObjectURL(currentObjectUrl);
      }
    };
  }, [selectedOrder, prescriptionPageIndex]);

  useEffect(() => {
    fetchOrders();
  }, [filter, dateFilter, debouncedSearch]);

  useEffect(() => {
    setPrescriptionPageIndex(0);
    if (selectedOrder && selectedOrder.prescription_uploaded) {
      fetchOcrData(selectedOrder.order_id);
    } else {
      setOcrData(null);
    }
  }, [selectedOrder]);

  const fetchOcrData = async (orderId) => {
    try {
      setOcrLoading(true);
      const data = await staffOrderService.getOcr(orderId);
      if (data && data.status !== 'NOT_PROCESSED') {
        setOcrData(data);
      } else {
        setOcrData(null);
      }
    } catch (error) {
      console.error('Error fetching OCR data:', error);
      setOcrData(null);
    } finally {
      setOcrLoading(false);
    }
  };

  const handleRescanOcr = async (orderId) => {
    try {
      setOcrLoading(true);
      const data = await staffOrderService.rescanOcr(orderId);
      if (data && data.status !== 'NOT_PROCESSED') {
        setOcrData(data);
        showAlert({ type: 'success', message: 'Prescription scanned successfully with AI', title: 'AI OCR Analysis' });
      } else {
        setOcrData(null);
        showAlert({ type: 'warning', message: 'Could not extract medicines from this document', title: 'OCR Result' });
      }
    } catch (error) {
      console.error('Error rescanning OCR:', error);
      const msg = error.details?.message || error.message || 'Failed to scan prescription';
      showAlert({ type: 'error', message: msg, title: 'AI OCR Scan' });
    } finally {
      setOcrLoading(false);
    }
  };

  const fetchOrders = async () => {
    try {
      setLoading(true);
      const params = {};
      
      if (filter === 'needs_review') {
        params.requires_review = true;
      } else if (filter !== 'all') {
        params.status = filter;
      }
      
      if (dateFilter.start) {
        params.start_date = dateFilter.start;
      }
      if (dateFilter.end) {
        params.end_date = dateFilter.end;
      }
      if (debouncedSearch) {
        params.search = debouncedSearch;
      }

      const res = await staffOrderService.list(params);
      setOrders(res.orders || []);
    } catch (error) {
      console.error('Error fetching orders:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleReviewPrescription = async (orderId, action) => {
    let notes = '';
    if (action === 'reject') {
      notes = await showPrompt('Please provide a reason for rejection:', 'Reject Prescription');
      if (!notes) return; // cancelled
    }

    try {
      setActionLoading(orderId);
      await staffOrderService.reviewPrescription(orderId, { action, notes });
      showAlert({ type: 'success', message: `Prescription ${action}d successfully` });
      fetchOrders();
      setSelectedOrder(null);
    } catch (error) {
      console.error(`Error ${action}ing prescription:`, error);
      const msg =
        error.details?.message ||
        error.message ||
        error.response?.data?.error?.message ||
        error.response?.data?.message ||
        `Failed to ${action} prescription`;
      showAlert({ type: 'error', message: msg, title: 'Prescription Review' });
    } finally {
      setActionLoading(null);
    }
  };

  const handleConfirmOcr = async (orderId) => {
    try {
      setOcrLoading(true);
      await staffOrderService.confirmOcr(orderId);
      showAlert({ type: 'success', message: 'OCR verification confirmed' });
      fetchOcrData(orderId);
    } catch (error) {
      console.error('Error confirming OCR:', error);
      const msg =
        error.details?.message ||
        error.message ||
        error.response?.data?.error?.message ||
        error.response?.data?.message ||
        'Failed to confirm OCR';
      showAlert({ type: 'error', message: msg, title: 'OCR Verification' });
    } finally {
      setOcrLoading(false);
    }
  };

  const handleUpdateStatus = async (orderId, currentStatus) => {
    setEditingOrderId(orderId);
    setInlineStatus(currentStatus || 'Processing');
    setCustomStatus('');
  };

  const submitInlineStatus = async (orderId) => {
    const finalStatus = inlineStatus === 'Custom' ? customStatus : inlineStatus;
    if (!finalStatus.trim()) {
      showAlert({ type: 'warning', message: 'Status cannot be empty', title: 'Warning' });
      return;
    }

    let otp = null;
    if (finalStatus === 'Delivered') {
      otp = await showPrompt('Please enter the 4-digit Delivery OTP provided by the customer:', 'Verify Delivery OTP');
      if (!otp) {
        return; // User cancelled the prompt
      }
    }

    try {
      setActionLoading(orderId);
      await staffOrderService.updateStatus(orderId, { status: finalStatus, otp });
      showAlert({ type: 'success', message: 'Order status updated successfully', title: 'Success' });
      fetchOrders();
      setEditingOrderId(null);
    } catch (err) {
      console.error('Error updating order status:', err);
      const errorMessage =
        err.details?.message ||
        err.message ||
        err.response?.data?.error?.message ||
        err.response?.data?.message ||
        'Error updating order status';

      const isInvalidOtp =
        err.code === 'INVALID_OTP' ||
        err.details?.code === 'INVALID_OTP' ||
        err.response?.data?.error?.details?.code === 'INVALID_OTP' ||
        err.response?.data?.code === 'INVALID_OTP' ||
        /invalid.*otp|invalid.*pin|delivery otp/i.test(errorMessage);

      if (isInvalidOtp) {
        setOtpErrorModal(orderId);
        showAlert({
          type: 'error',
          message: errorMessage || 'Invalid delivery OTP. Verification failed.',
          title: 'Invalid OTP'
        });
      } else {
        showAlert({
          type: 'error',
          message: errorMessage,
          title: 'Error'
        });
      }
    } finally {
      setActionLoading(null);
    }
  };

  const handleRegenerateOtp = async (orderId) => {
    try {
      setOtpErrorModal(null);
      await staffOrderService.regenerateOtp(orderId);
      showAlert({ type: 'success', message: 'OTP regenerated successfully. Customer can view new PIN.', title: 'Success' });
      setInlineStatus('Delivered');
      setEditingOrderId(orderId);
      submitInlineStatus(orderId);
    } catch (err) {
      console.error('Error regenerating OTP:', err);
      const errMsg = err.details?.message || err.message || err.response?.data?.error?.message || err.response?.data?.message || 'Error regenerating OTP';
      showAlert({ type: 'error', message: errMsg, title: 'Error' });
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      'Pending Review': 'bg-yellow-50 text-yellow-700 ring-yellow-600/20',
      'Approved': 'bg-blue-50 text-blue-700 ring-blue-600/20',
      'Processing': 'bg-primary-50 text-primary-700 ring-primary-600/20',
      'Out for Delivery': 'bg-purple-50 text-purple-700 ring-purple-600/20',
      'Delivered': 'bg-green-50 text-green-700 ring-green-600/20',
      'Rejected': 'bg-red-50 text-red-700 ring-red-600/20',
      'Cancelled': 'bg-slate-50 text-slate-700 ring-slate-600/20'
    };
    return colors[status] || 'bg-slate-50 text-slate-700 ring-slate-600/20';
  };

  // Skeleton Row Component
  const SkeletonRow = () => (
    <tr className="animate-pulse">
      <td className="px-4 py-3.5 whitespace-nowrap"><div className="h-4 bg-slate-200 rounded w-12"></div></td>
      <td className="px-4 py-3.5 whitespace-nowrap">
        <div className="h-4 bg-slate-200 rounded w-28 mb-1.5"></div>
        <div className="h-3 bg-slate-200 rounded w-40"></div>
      </td>
      <td className="px-4 py-3.5 whitespace-nowrap"><div className="h-4 bg-slate-200 rounded w-20"></div></td>
      <td className="px-4 py-3.5 whitespace-nowrap"><div className="h-4 bg-slate-200 rounded w-16"></div></td>
      <td className="px-4 py-3.5 whitespace-nowrap"><div className="h-6 bg-slate-200 rounded-full w-20"></div></td>
      <td className="px-4 py-3.5 whitespace-nowrap"><div className="h-6 bg-slate-200 rounded-full w-20"></div></td>
      <td className="px-4 py-3.5 whitespace-nowrap sticky right-0 bg-white"><div className="h-4 bg-slate-200 rounded w-20"></div></td>
    </tr>
  );

  return (
    <div className="min-h-screen bg-slate-50">
      <StaffNavbar activePage="online-orders" />
      <div className="p-6">
      <div className="mb-6 flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Online Customer Orders</h2>
          <p className="mt-1 text-sm text-slate-500">
            Manage and process e-commerce purchases • <span className="font-medium text-slate-700">{new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}</span>
          </p>
        </div>
        
        <div className="flex flex-col sm:flex-row items-center gap-4">
          {/* Search Bar */}
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <svg className="h-4 w-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <input
              type="text"
              placeholder="Search by ID or Name..."
              className="pl-10 pr-4 py-1.5 border border-slate-200 rounded-lg text-sm focus:ring-primary-500 focus:border-primary-500 bg-white shadow-sm w-full sm:w-64"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          {/* Date Filters */}
          <div className="flex items-center gap-2 bg-white px-3 py-1.5 rounded-lg border border-slate-200 shadow-sm">
            <svg className="w-5 h-5 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <div className="flex items-center gap-1">
              <input
                type="date"
                value={dateFilter.start}
                onChange={(e) => setDateFilter(prev => ({ ...prev, start: e.target.value }))}
                className="text-sm border-none focus:ring-0 text-slate-600 bg-transparent cursor-pointer p-1"
                aria-label="Start date"
              />
              <span className="text-slate-400 font-medium text-xs">to</span>
              <input
                type="date"
                value={dateFilter.end}
                onChange={(e) => setDateFilter(prev => ({ ...prev, end: e.target.value }))}
                className="text-sm border-none focus:ring-0 text-slate-600 bg-transparent cursor-pointer p-1"
                aria-label="End date"
              />
            </div>
            {(dateFilter.start || dateFilter.end) && (
              <button 
                onClick={() => setDateFilter({ start: '', end: '' })}
                className="ml-1 text-slate-400 hover:text-slate-600 p-1 rounded-full hover:bg-slate-100 transition-colors"
                title="Clear dates"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            )}
          </div>
          </div>
        </div>
        
        {/* Filters */}
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setFilter('all')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-primary-500 ${
              filter === 'all' 
                ? 'bg-primary-600 text-white shadow-sm' 
                : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            All Orders
          </button>
          <button
            onClick={() => setFilter('needs_review')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-red-500 ${
              filter === 'needs_review' 
                ? 'bg-red-600 text-white shadow-sm' 
                : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            Needs Review
          </button>
          <button
            onClick={() => setFilter('Processing')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-primary-500 ${
              filter === 'Processing' 
                ? 'bg-primary-600 text-white shadow-sm' 
                : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            Processing
          </button>
          <button
            onClick={() => setFilter('Delivered')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-green-500 ${
              filter === 'Delivered' 
                ? 'bg-green-600 text-white shadow-sm' 
                : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            Delivered
          </button>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto min-h-[400px]">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-slate-50">
              <tr>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Order ID</th>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Customer</th>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Date</th>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Total</th>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Status</th>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Prescription</th>
                <th scope="col" className="px-4 py-3.5 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider sticky right-0 bg-slate-50 shadow-[-6px_0_10px_-4px_rgba(0,0,0,0.06)] z-10">Actions</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-200">
              {loading ? (
                <>
                  <SkeletonRow />
                  <SkeletonRow />
                  <SkeletonRow />
                  <SkeletonRow />
                  <SkeletonRow />
                </>
              ) : orders.length === 0 ? (
                <tr>
                  <td colSpan="7" className="px-6 py-16 text-center">
                    <svg className="mx-auto h-12 w-12 text-slate-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 002-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                    </svg>
                    <p className="mt-4 text-sm text-slate-500 font-medium">No orders found matching your filters</p>
                  </td>
                </tr>
              ) : (
                orders.map((order) => (
                  <tr key={order.order_id} className="hover:bg-slate-50 group transition-colors">
                    <td className="px-4 py-3.5 whitespace-nowrap text-sm font-semibold text-slate-900">
                      #{order.order_id}
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <div className="flex flex-col max-w-[200px]">
                        <span className="text-sm font-semibold text-slate-900 truncate" title={order.customer_name}>{order.customer_name}</span>
                        <span className="text-xs text-slate-500 truncate" title={order.customer_email}>{order.customer_email}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap text-sm text-slate-500">
                      {new Date(order.order_date).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })}
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap text-sm font-bold text-slate-900">
                      ₹{order.total_amount.toFixed(2)}
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <StatusBadge status={order.status} />
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap text-sm">
                      {order.requires_prescription ? (
                        <div className="flex flex-col items-start gap-1">
                          <StatusBadge status={order.prescription_status} />
                          {order.prescription_pages_count > 1 && (
                            <span className="text-[11px] font-semibold text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded">
                              {order.prescription_pages_count} pages
                            </span>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-400 italic">N/A</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap text-sm font-medium sticky right-0 bg-white group-hover:bg-slate-50 shadow-[-6px_0_10px_-4px_rgba(0,0,0,0.06)] z-10 transition-colors">
                      <div className="flex items-center gap-2.5 flex-nowrap">
                        {order.prescription_uploaded && (
                          <button
                            onClick={() => setSelectedOrder(order)}
                            className="text-primary-600 hover:text-primary-800 transition-colors focus:outline-none focus:underline font-medium text-xs sm:text-sm whitespace-nowrap"
                          >
                            {order.needs_review ? 'Review Rx' : 'View Rx'}
                          </button>
                        )}
                        
                        {editingOrderId === order.order_id ? (
                          <div className="flex items-center gap-1.5 flex-nowrap">
                            <select
                              autoFocus
                              value={inlineStatus}
                              onChange={(e) => setInlineStatus(e.target.value)}
                              className="border border-slate-300 rounded-md shadow-sm focus:border-primary-500 focus:ring-1 focus:ring-primary-500 text-xs py-1 px-2 bg-white text-slate-800 font-medium"
                              onKeyDown={(e) => {
                                if (e.key === 'Enter' && inlineStatus !== 'Custom') submitInlineStatus(order.order_id);
                                if (e.key === 'Escape') setEditingOrderId(null);
                              }}
                            >
                              <option value="Processing">Processing</option>
                              <option value="Out for Delivery">Out for Delivery</option>
                              <option value="Delivered">Delivered</option>
                              <option value="Custom">Custom</option>
                            </select>
                            
                            {inlineStatus === 'Custom' && (
                              <input
                                type="text"
                                maxLength={10}
                                placeholder="Max 10 chars"
                                value={customStatus}
                                onChange={(e) => setCustomStatus(e.target.value)}
                                onKeyDown={(e) => {
                                  if (e.key === 'Enter') submitInlineStatus(order.order_id);
                                  if (e.key === 'Escape') setEditingOrderId(null);
                                }}
                                className="border border-slate-300 rounded-md shadow-sm focus:border-primary-500 focus:ring-1 focus:ring-primary-500 text-xs py-1 px-2 w-24 text-slate-800"
                              />
                            )}
                            
                            <button
                              onClick={() => submitInlineStatus(order.order_id)}
                              disabled={actionLoading === order.order_id}
                              className="text-white bg-primary-600 hover:bg-primary-700 active:bg-primary-800 px-2.5 py-1 rounded shadow-sm text-xs font-semibold focus:outline-none focus:ring-2 focus:ring-primary-500 transition-colors whitespace-nowrap flex items-center justify-center min-w-[52px]"
                            >
                              {actionLoading === order.order_id ? (
                                <svg className="animate-spin h-3.5 w-3.5 text-white" fill="none" viewBox="0 0 24 24">
                                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                                </svg>
                              ) : 'Submit'}
                            </button>
                            <button
                              onClick={() => setEditingOrderId(null)}
                              className="text-slate-500 hover:text-slate-700 bg-slate-100 hover:bg-slate-200 px-2 py-1 text-xs font-medium rounded transition-colors whitespace-nowrap focus:outline-none"
                            >
                              Cancel
                            </button>
                          </div>
                        ) : order.status === 'Delivered' ? (
                          !order.prescription_uploaded && (
                            <span className="text-slate-400 text-xs italic">Completed</span>
                          )
                        ) : (
                          <button
                            onClick={() => handleUpdateStatus(order.order_id, order.status)}
                            disabled={actionLoading === order.order_id}
                            className="text-primary-600 hover:text-primary-800 transition-colors focus:outline-none focus:underline font-medium text-xs sm:text-sm flex items-center whitespace-nowrap"
                          >
                            {actionLoading === order.order_id ? (
                              <svg className="animate-spin h-3.5 w-3.5 text-primary-600 mr-1" fill="none" viewBox="0 0 24 24">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                              </svg>
                            ) : null}
                            Update Status
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Review Modal */}
      {selectedOrder && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-fade-in">
          <div className="bg-white rounded-2xl shadow-xl p-8 max-w-4xl w-full max-h-[90vh] overflow-y-auto transform transition-all">
            <div className="flex justify-between items-start mb-6">
              <h3 className="text-2xl font-bold text-slate-900">
                {selectedOrder.needs_review || selectedOrder.prescription_status === 'Pending Review' ? 'Review Prescription' : 'View Prescription'}
              </h3>
              <button onClick={() => setSelectedOrder(null)} className="text-slate-400 hover:text-slate-600 transition-colors">
                <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
              </button>
            </div>
            
            <div className="mb-8 bg-slate-50 p-6 rounded-xl border border-slate-100">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                <div>
                  <p className="text-sm font-medium text-slate-500 mb-1">Order Number</p>
                  <p className="text-base font-bold text-slate-900">#{selectedOrder.order_id}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-500 mb-1">Customer</p>
                  <p className="text-base font-bold text-slate-900">{selectedOrder.customer_name}</p>
                  <p className="text-sm text-slate-600">{selectedOrder.customer_email}</p>
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-500 mb-1">Order Total</p>
                  <p className="text-xl font-bold text-primary-600">₹{selectedOrder.total_amount.toFixed(2)}</p>
                </div>
              </div>
            </div>
              
            <div className="mb-8 grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Left Side: Original Image / Multi-Page Viewer */}
              {(() => {
                const filePaths = selectedOrder.prescription_file_paths && selectedOrder.prescription_file_paths.length > 0
                  ? selectedOrder.prescription_file_paths
                  : (selectedOrder.prescription_file_path ? [selectedOrder.prescription_file_path] : []);
                const currentPath = filePaths[prescriptionPageIndex] || filePaths[0];
                const isPdf = currentPath && currentPath.toLowerCase().endsWith('.pdf');

                return (
                  <div>
                    <div className="flex justify-between items-center mb-3">
                      <h4 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
                        Original Prescription {filePaths.length > 1 ? `(${filePaths.length} Pages)` : ''}
                      </h4>
                      {filePaths.length > 1 && (
                        <div className="flex items-center space-x-1.5 bg-slate-100 px-2 py-1 rounded-lg">
                          <button
                            type="button"
                            disabled={prescriptionPageIndex === 0}
                            onClick={() => setPrescriptionPageIndex(p => Math.max(0, p - 1))}
                            className="px-2 py-0.5 text-xs font-semibold rounded bg-white shadow-xs hover:bg-slate-50 disabled:opacity-30 disabled:cursor-not-allowed transition"
                          >
                            &larr; Prev
                          </button>
                          <span className="text-xs font-bold text-slate-700 px-1">
                            {prescriptionPageIndex + 1} / {filePaths.length}
                          </span>
                          <button
                            type="button"
                            disabled={prescriptionPageIndex >= filePaths.length - 1}
                            onClick={() => setPrescriptionPageIndex(p => Math.min(filePaths.length - 1, p + 1))}
                            className="px-2 py-0.5 text-xs font-semibold rounded bg-white shadow-xs hover:bg-slate-50 disabled:opacity-30 disabled:cursor-not-allowed transition"
                          >
                            Next &rarr;
                          </button>
                        </div>
                      )}
                    </div>

                    {selectedOrder.prescription_uploaded && currentPath ? (
                      <div className="border border-slate-200 rounded-xl p-4 bg-white flex flex-col items-center shadow-xs">
                        {isPdf ? (
                          <div className="w-full text-center py-10">
                            <svg className="w-16 h-16 mx-auto text-red-500 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                            </svg>
                            <p className="text-sm font-semibold text-slate-700 mb-3">PDF Prescription Document (Page {prescriptionPageIndex + 1})</p>
                            <a
                              href={prescriptionBlobUrl || getUploadUrl(currentPath)}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 shadow-sm"
                            >
                              Open PDF in New Tab &rarr;
                            </a>
                          </div>
                        ) : (
                          <div className="w-full flex flex-col items-center">
                            <img 
                              src={prescriptionBlobUrl || getUploadUrl(currentPath)}
                              alt={`Prescription Page ${prescriptionPageIndex + 1}`}
                              className="max-w-full h-auto max-h-[440px] object-contain rounded shadow-sm hover:scale-[1.02] transition-transform cursor-pointer"
                              onClick={() => window.open(prescriptionBlobUrl || getUploadUrl(currentPath), '_blank')}
                              onError={(e) => {
                                e.target.onerror = null;
                                e.target.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="400" height="300"%3E%3Crect fill="%23f8fafc" width="400" height="300"/%3E%3Ctext x="50%25" y="50%25" dominant-baseline="middle" text-anchor="middle" fill="%2394a3b8" font-family="sans-serif" font-size="16"%3EPrescription Image Not Available%3C/text%3E%3C/svg%3E';
                              }}
                            />
                            <div className="mt-3 flex justify-between w-full text-xs text-slate-500 px-1">
                              <a 
                                href={prescriptionBlobUrl || getUploadUrl(currentPath)} 
                                target="_blank" 
                                rel="noreferrer"
                                className="text-indigo-600 hover:underline flex items-center font-medium"
                              >
                                <svg className="w-3.5 h-3.5 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                                </svg>
                                Open Full Resolution
                              </a>
                              <span className="font-medium text-slate-600">Page {prescriptionPageIndex + 1} of {filePaths.length}</span>
                            </div>
                          </div>
                        )}

                        {/* Page Selector Badges for Multiple Pages */}
                        {filePaths.length > 1 && (
                          <div className="flex flex-wrap gap-2 mt-4 pt-3 border-t border-slate-100 w-full justify-center">
                            {filePaths.map((path, idx) => (
                              <button
                                key={idx}
                                type="button"
                                onClick={() => setPrescriptionPageIndex(idx)}
                                className={`px-3 py-1.5 text-xs font-bold rounded-lg border transition ${
                                  idx === prescriptionPageIndex
                                    ? 'bg-indigo-600 text-white border-indigo-600 shadow-sm'
                                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                                }`}
                              >
                                Page {idx + 1}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="border-2 border-dashed border-slate-300 rounded-xl p-12 text-center bg-slate-50 h-full flex flex-col justify-center">
                        <svg className="mx-auto h-12 w-12 text-slate-400 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                        <p className="text-sm font-medium text-slate-600">Prescription not available</p>
                      </div>
                    )}
                  </div>
                );
              })()}
              
              {/* Right Side: OCR Extractions */}
              <div className="flex flex-col h-full">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center">
                    <svg className="w-4 h-4 mr-2 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
                    AI Extractions
                  </h4>
                  {selectedOrder && selectedOrder.prescription_uploaded && (
                    <button
                      type="button"
                      onClick={() => handleRescanOcr(selectedOrder.order_id)}
                      disabled={ocrLoading}
                      className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 flex items-center gap-1.5 px-2.5 py-1 rounded-md hover:bg-indigo-50 border border-indigo-200 transition disabled:opacity-50"
                      title="Re-run AI prescription analysis"
                    >
                      <svg className={`w-3.5 h-3.5 ${ocrLoading ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                      </svg>
                      {ocrLoading ? 'Analyzing...' : 'Re-scan with AI'}
                    </button>
                  )}
                </div>
                
                <div className="border border-slate-200 rounded-xl p-4 bg-white flex-1 overflow-y-auto max-h-[500px]">
                  {ocrLoading ? (
                    <div className="flex flex-col items-center justify-center h-full py-12">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mb-4"></div>
                      <p className="text-slate-500 text-sm font-medium">Scanning with AI OCR...</p>
                      <p className="text-slate-400 text-xs mt-1">Analyzing prescription text & matching medicines</p>
                    </div>
                  ) : !ocrData ? (
                    <div className="flex flex-col items-center justify-center h-full py-10 text-center px-4">
                      <div className="w-12 h-12 rounded-full bg-indigo-50 text-indigo-600 flex items-center justify-center mb-3">
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
                      </div>
                      <p className="text-slate-800 font-semibold text-sm mb-1">Prescription Ready for Analysis</p>
                      <p className="text-slate-500 text-xs mb-4 max-w-xs">Scan and extract medicines, dosages, and match with inventory automatically.</p>
                      <button
                        type="button"
                        onClick={() => handleRescanOcr(selectedOrder.order_id)}
                        disabled={ocrLoading}
                        className="inline-flex items-center px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold rounded-lg transition shadow-sm"
                      >
                        ⚡ Scan & Extract Medicines
                      </button>
                    </div>
                  ) : ocrData.status === 'PROCESSING' ? (
                    <div className="flex flex-col items-center justify-center h-full py-12 text-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mb-4"></div>
                      <p className="text-indigo-600 font-medium">Processing...</p>
                      <p className="text-slate-500 text-xs mt-1">AI is actively analyzing this image.</p>
                    </div>
                  ) : (
                    <div className="space-y-4">
                      {(!ocrData.extractions || ocrData.extractions.length === 0) ? (
                        <div className="text-center py-8 px-4">
                          <div className="w-10 h-10 rounded-full bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto mb-2.5">
                            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                            </svg>
                          </div>
                          <p className="text-slate-800 font-semibold text-xs mb-1">Prescription Scan Completed</p>
                          <p className="text-slate-500 text-xs mb-3 max-w-xs mx-auto">Document text parsed. Pharmacist can review the prescription image directly and confirm items.</p>
                          {ocrData.raw_text && (
                            <details className="text-left text-xs bg-slate-50 p-2.5 rounded border border-slate-200 mb-3 max-h-32 overflow-y-auto">
                              <summary className="font-semibold text-indigo-600 cursor-pointer">View Detected Text</summary>
                              <pre className="whitespace-pre-wrap mt-1 text-[11px] text-slate-600 font-mono">{ocrData.raw_text}</pre>
                            </details>
                          )}
                          <button
                            type="button"
                            onClick={() => handleRescanOcr(selectedOrder.order_id)}
                            disabled={ocrLoading}
                            className="inline-flex items-center px-3 py-1.5 border border-indigo-200 text-indigo-600 hover:bg-indigo-50 text-xs font-semibold rounded-lg transition"
                          >
                            ⚡ Re-scan Document
                          </button>
                        </div>
                      ) : (
                        ocrData.extractions.map((med, idx) => (
                          <div key={idx} className="border border-slate-100 bg-slate-50 rounded-lg p-3">
                            <div className="flex justify-between items-start mb-2">
                                        <div className="flex flex-wrap gap-2 mb-2 w-full">
                                          {med.match_status === 'HIGH' && (
                                            <span className="bg-emerald-100 text-emerald-800 text-[10px] uppercase font-bold px-2 py-0.5 rounded-full">
                                              High Match ({Math.round(med.confidence_score)}%)
                                            </span>
                                          )}
                                          {med.match_status === 'MEDIUM' && (
                                            <span className="bg-amber-100 text-amber-800 text-[10px] uppercase font-bold px-2 py-0.5 rounded-full">
                                              Medium Match ({Math.round(med.confidence_score)}%)
                                            </span>
                                          )}
                                          {med.match_status === 'AMBIGUOUS' && (
                                            <span className="bg-orange-100 text-orange-800 text-[10px] uppercase font-bold px-2 py-0.5 rounded-full flex items-center gap-1">
                                              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>
                                              Ambiguous
                                            </span>
                                          )}
                                          {med.match_status === 'LOW' && (
                                            <span className="bg-rose-100 text-rose-800 text-[10px] uppercase font-bold px-2 py-0.5 rounded-full">
                                              Low Match - Verify
                                            </span>
                                          )}
                                          {med.match_status === 'NO_MATCH' && (
                                            <span className="bg-slate-100 text-slate-800 text-[10px] uppercase font-bold px-2 py-0.5 rounded-full">
                                              No DB Match
                                            </span>
                                          )}
                                        </div>
                            </div>
                            
                            <div className="mb-2">
                                          <label className="block text-[10px] uppercase text-slate-500 font-medium mb-1">Medicine Name</label>
                                          {med.match_status === 'AMBIGUOUS' && med.candidate_medicines ? (
                                            <select
                                              className="w-full text-sm border-slate-200 rounded-md focus:ring-indigo-500 focus:border-indigo-500 p-2 border bg-white"
                                              value={med.extracted_name}
                                              onChange={(e) => {
                                                const newExtractions = [...ocrData.extractions];
                                                newExtractions[idx].extracted_name = e.target.value;
                                                setOcrData({...ocrData, extractions: newExtractions});
                                              }}
                                            >
                                              <option value="" disabled>Select best match...</option>
                                              {med.candidate_medicines.map((cand, i) => (
                                                <option key={i} value={cand.med_name}>
                                                  {cand.med_name} {cand.med_strength} ({Math.round(cand.score)}%)
                                                </option>
                                              ))}
                                              <option value={med.extracted_name}>Keep OCR: {med.extracted_name}</option>
                                            </select>
                                          ) : (
                                            <input 
                                              type="text" 
                                              value={med.extracted_name || ''} 
                                              onChange={(e) => {
                                                const newExtractions = [...ocrData.extractions];
                                                newExtractions[idx].extracted_name = e.target.value;
                                                setOcrData({...ocrData, extractions: newExtractions});
                                              }}
                                              className="w-full text-sm border-slate-200 rounded-md focus:ring-indigo-500 focus:border-indigo-500 p-2 border bg-white"
                                            />
                                          )}
                            </div>

                            <div className="grid grid-cols-2 gap-2 mt-2">
                              <div>
                                <label className="text-[10px] uppercase text-slate-500 font-medium">Strength</label>
                                <input type="text" defaultValue={med.extracted_strength} className="w-full text-sm p-1 border rounded" />
                              </div>
                              <div>
                                <label className="text-[10px] uppercase text-slate-500 font-medium">Dosage</label>
                                <input type="text" defaultValue={med.extracted_dosage} className="w-full text-sm p-1 border rounded" />
                              </div>
                            </div>
                          </div>
                        ))
                      )}
                      
                      {ocrData.extractions.length > 0 && (
                        <div className="pt-3 border-t mt-4 flex justify-between items-center">
                          <span className="text-xs text-slate-500">
                            Confidence: {Math.round(ocrData.overall_confidence || 0)}%
                          </span>
                          <button 
                            onClick={() => handleConfirmOcr(selectedOrder.order_id)}
                            disabled={ocrData.status === 'VERIFIED'}
                            className="text-xs bg-indigo-50 text-indigo-700 hover:bg-indigo-100 px-3 py-1.5 rounded font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                          >
                            {ocrData.status === 'VERIFIED' ? 'Verified' : 'Confirm Verification'}
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {selectedOrder.prescription_status === 'Pending Review' || selectedOrder.needs_review ? (
              <div className="flex flex-col sm:flex-row space-y-3 sm:space-y-0 sm:space-x-4 border-t pt-6">
                <button
                  onClick={() => handleReviewPrescription(selectedOrder.order_id, 'approve')}
                  disabled={actionLoading === selectedOrder.order_id}
                  className="flex-1 bg-green-600 text-white py-3 px-4 rounded-lg hover:bg-green-700 hover:shadow-md transition-all duration-200 font-semibold focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 flex justify-center items-center"
                >
                  {actionLoading === selectedOrder.order_id ? (
                    <svg className="animate-spin h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg>
                  ) : (
                    <svg className="h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" /></svg>
                  )}
                  Approve Prescription
                </button>
                <button
                  onClick={() => handleReviewPrescription(selectedOrder.order_id, 'reject')}
                  disabled={actionLoading === selectedOrder.order_id}
                  className="flex-1 bg-red-600 text-white py-3 px-4 rounded-lg hover:bg-red-700 hover:shadow-md transition-all duration-200 font-semibold focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 disabled:opacity-50 flex justify-center items-center"
                >
                  <svg className="h-5 w-5 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
                  Reject Prescription
                </button>
                <button
                  onClick={() => setSelectedOrder(null)}
                  className="flex-1 bg-white border border-slate-300 text-slate-700 py-3 px-4 rounded-lg hover:bg-slate-50 transition-colors duration-200 font-semibold focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-slate-500"
                >
                  Cancel
                </button>
              </div>
            ) : (
              <div className="flex flex-col sm:flex-row items-center justify-between gap-4 border-t pt-6">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Prescription Status:</span>
                  <StatusBadge status={selectedOrder.prescription_status} />
                  {selectedOrder.staff_notes && (
                    <span className="text-xs text-slate-500 italic max-w-md truncate" title={selectedOrder.staff_notes}>
                      ({selectedOrder.staff_notes})
                    </span>
                  )}
                </div>
                <button
                  onClick={() => setSelectedOrder(null)}
                  className="w-full sm:w-auto bg-white border border-slate-300 text-slate-700 py-2.5 px-6 rounded-lg hover:bg-slate-50 transition-colors font-semibold text-sm focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-slate-500 shadow-sm"
                >
                  Close
                </button>
              </div>
            )}
          </div>
        </div>
      )}
      
      {/* OTP Error Modal */}
      {otpErrorModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-xl w-full max-w-md overflow-hidden flex flex-col">
            <div className="p-6 text-center">
              <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <svg className="w-8 h-8 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <h3 className="text-xl font-bold text-slate-900 mb-2">Incorrect OTP / PIN</h3>
              <p className="text-slate-600 text-sm">The delivery PIN you entered is invalid. Please verify the 4-digit PIN with the customer or generate a new PIN.</p>
            </div>
            <div className="p-4 bg-slate-50 border-t border-slate-100 flex items-center gap-2.5">
              <button
                onClick={() => setOtpErrorModal(null)}
                className="px-3.5 py-2.5 bg-white border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-100 font-semibold text-xs transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  const orderId = otpErrorModal;
                  setOtpErrorModal(null);
                  setInlineStatus('Delivered');
                  setEditingOrderId(orderId);
                  submitInlineStatus(orderId);
                }}
                className="flex-1 bg-white border border-slate-300 text-slate-700 py-2.5 rounded-lg hover:bg-slate-100 font-semibold text-xs transition-colors"
              >
                Try Again
              </button>
              <button
                onClick={() => handleRegenerateOtp(otpErrorModal)}
                className="flex-1 bg-primary-600 text-white py-2.5 rounded-lg hover:bg-primary-700 font-semibold text-xs transition-colors shadow-sm"
              >
                Regenerate OTP
              </button>
            </div>
          </div>
        </div>
      )}
      
      </div>
    </div>
  );
};

export default OnlineOrders;
