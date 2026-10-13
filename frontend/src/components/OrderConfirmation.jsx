import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import { customerOrderService } from '../services/customerOrder.service';

const OrderConfirmation = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { orderId, total, requiresReview } = location.state || {};
  const [ocrData, setOcrData] = useState(null);
  const [isPolling, setIsPolling] = useState(requiresReview);

  useEffect(() => {
    let intervalId;
    
    if (isPolling && orderId) {
      intervalId = setInterval(async () => {
        try {
          const res = await customerOrderService.getOcrResults(orderId);
          if (res && res.status) {
            setOcrData(res);
            if (res.status === 'COMPLETED' || res.status === 'VERIFIED' || res.status === 'FAILED') {
              setIsPolling(false);
            }
          }
        } catch (err) {
          console.error("Error fetching OCR status:", err);
          setIsPolling(false); // Stop on error to prevent spam
        }
      }, 2000); // Poll every 2 seconds
    }
    
    return () => {
      if (intervalId) clearInterval(intervalId);
    };
  }, [isPolling, orderId]);

  if (!orderId) {
    navigate('/shop');
    return null;
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4 sm:p-6 font-sans">
      <div className="max-w-3xl w-full bg-white rounded-2xl shadow-xl border border-slate-100 p-6 sm:p-7 animate-fade-in my-auto">
        {/* Header Banner */}
        <div className="flex items-center gap-4 pb-5 mb-5 border-b border-slate-100">
          <div className="h-12 w-12 sm:h-14 sm:w-14 rounded-2xl bg-emerald-50 border border-emerald-100 flex items-center justify-center shrink-0">
            <svg className="h-7 w-7 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
            </svg>
          </div>
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 leading-tight">Order Placed Successfully!</h1>
            <p className="text-xs sm:text-sm text-slate-500 mt-0.5">Thank you for your order. We're getting it ready for you.</p>
          </div>
        </div>

        {/* 2-Column Responsive Body */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-5">
          {/* Left Column: Order Summary, Status & OCR */}
          <div className="space-y-3.5">
            {/* Order Details Mini-Card */}
            <div className="bg-slate-50/80 rounded-xl p-4 border border-slate-200/60 grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-0.5">Order ID</p>
                <p className="text-base sm:text-lg font-bold text-primary-600">#{orderId}</p>
              </div>
              <div className="text-right">
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-0.5">Total Amount</p>
                <p className="text-base sm:text-lg font-bold text-slate-900">₹{total?.toFixed(2)}</p>
              </div>
            </div>

            {/* Status Alert */}
            {requiresReview ? (
              <div className="bg-amber-50/90 border border-amber-200/80 p-3.5 rounded-xl flex items-start gap-3">
                <svg className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <div>
                  <h3 className="text-xs font-bold text-amber-900 uppercase tracking-wider">Prescription Under Review</h3>
                  <p className="text-xs text-amber-800 mt-0.5 leading-relaxed">
                    Your prescription is being reviewed by our pharmacist. You'll receive an update once it's approved.
                  </p>
                </div>
              </div>
            ) : (
              <div className="bg-emerald-50/90 border border-emerald-200/80 p-3.5 rounded-xl flex items-start gap-3">
                <svg className="h-5 w-5 text-emerald-600 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                <div>
                  <h3 className="text-xs font-bold text-emerald-900 uppercase tracking-wider">Order Confirmed</h3>
                  <p className="text-xs text-emerald-800 mt-0.5 leading-relaxed">
                    Your order is being processed and will be delivered soon.
                  </p>
                </div>
              </div>
            )}

            {/* OCR Analysis Box */}
            {requiresReview && ocrData && (
              <div className="border border-indigo-100 rounded-xl overflow-hidden bg-indigo-50/30">
                <div className="bg-indigo-50/80 px-3.5 py-2 border-b border-indigo-100 flex items-center justify-between">
                  <h3 className="text-xs font-bold text-indigo-900 flex items-center gap-1.5 uppercase tracking-wider">
                    <svg className="w-4 h-4 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                    </svg>
                    Smart Prescription Analysis
                  </h3>
                  {isPolling && (
                    <span className="flex h-2 w-2 relative" title="Analyzing...">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-500"></span>
                    </span>
                  )}
                </div>
                
                <div className="p-3 bg-white text-xs">
                  {ocrData.status === 'PROCESSING' && (
                    <div className="flex items-center gap-2.5 py-1">
                      <div className="animate-spin rounded-full h-3.5 w-3.5 border-2 border-indigo-600 border-t-transparent shrink-0"></div>
                      <p className="text-slate-600 text-xs">AI reading prescription for medicines...</p>
                    </div>
                  )}
                  
                  {(ocrData.status === 'COMPLETED' || ocrData.status === 'VERIFIED') && ocrData.extractions && (
                    <div className="space-y-1.5">
                      <p className="text-emerald-700 font-semibold text-xs">
                        Found {ocrData.extractions.length} medicine{ocrData.extractions.length !== 1 ? 's' : ''}:
                      </p>
                      <div className="max-h-24 overflow-y-auto space-y-1 pr-1">
                        {ocrData.extractions.map((med, idx) => (
                          <div key={idx} className="flex justify-between items-center p-1.5 bg-slate-50 rounded border border-slate-100">
                            <span className="font-semibold text-slate-800 truncate mr-2">{med.extracted_name}</span>
                            {med.match_status === 'HIGH' && (
                              <span className="px-1.5 py-0.5 bg-emerald-100 text-emerald-800 text-[10px] rounded font-bold shrink-0">In Stock</span>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  
                  {ocrData.status === 'FAILED' && (
                    <p className="text-slate-500 text-xs">Pharmacist will manually verify prescription.</p>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Right Column: What Happens Next & Actions */}
          <div className="bg-slate-50/70 rounded-xl p-4 border border-slate-200/60 flex flex-col justify-between">
            <div>
              <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider mb-3">What happens next?</h3>
              <div className="space-y-2.5">
                {requiresReview && (
                  <div className="flex items-start gap-2.5">
                    <div className="h-5 w-5 rounded-full bg-primary-100 text-primary-700 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                      1
                    </div>
                    <p className="text-xs text-slate-700 leading-tight">Our pharmacist will review your prescription</p>
                  </div>
                )}
                <div className="flex items-start gap-2.5">
                  <div className="h-5 w-5 rounded-full bg-primary-100 text-primary-700 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                    {requiresReview ? '2' : '1'}
                  </div>
                  <p className="text-xs text-slate-700 leading-tight">Your order will be packed and prepared for delivery</p>
                </div>
                <div className="flex items-start gap-2.5">
                  <div className="h-5 w-5 rounded-full bg-primary-100 text-primary-700 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                    {requiresReview ? '3' : '2'}
                  </div>
                  <p className="text-xs text-slate-700 leading-tight">You'll receive your order within 3-5 business days</p>
                </div>
                <div className="flex items-start gap-2.5">
                  <div className="h-5 w-5 rounded-full bg-primary-100 text-primary-700 font-bold text-xs flex items-center justify-center shrink-0 mt-0.5">
                    {requiresReview ? '4' : '3'}
                  </div>
                  <p className="text-xs text-slate-700 leading-tight">Pay cash on delivery when you receive your order</p>
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="mt-4 pt-3 border-t border-slate-200/80 space-y-2">
              <Link
                to={`/customer/orders/${orderId}`}
                className="block w-full text-center bg-primary-600 hover:bg-primary-700 text-white font-semibold py-2.5 px-4 rounded-xl shadow-xs transition duration-150 text-xs sm:text-sm"
              >
                View Order Details
              </Link>
              <div className="grid grid-cols-2 gap-2">
                <Link
                  to="/customer/orders"
                  className="block text-center bg-slate-200/80 hover:bg-slate-300 text-slate-700 font-medium py-2 px-3 rounded-lg text-xs transition duration-150 truncate"
                >
                  View All Orders
                </Link>
                <Link
                  to="/shop"
                  className="block text-center border border-slate-300 hover:bg-slate-100 text-slate-700 font-medium py-2 px-3 rounded-lg text-xs transition duration-150 truncate"
                >
                  Continue Shopping
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* Support Footer */}
        <div className="pt-3 border-t border-slate-100 text-center">
          <p className="text-xs text-slate-500">
            Need help? Contact us at{' '}
            <a href="mailto:support@mediflow.com" className="text-primary-600 hover:text-primary-800 font-medium">
              support@mediflow.com
            </a>
          </p>
        </div>
      </div>
    </div>
  );
};

export default OrderConfirmation;
