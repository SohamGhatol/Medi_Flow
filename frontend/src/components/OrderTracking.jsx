import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { customerOrderService } from '../services/customerOrder.service';
import StatusBadge from './common/StatusBadge';
import { RefreshCw } from 'lucide-react';

const OrderTracking = () => {
  const { orderId } = useParams();
  const [trackingData, setTrackingData] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchTracking();
  }, [orderId]);

  const fetchTracking = async () => {
    try {
      setLoading(true);
      const data = await customerOrderService.trackOrder(orderId);
      setTrackingData(data);
    } catch (error) {
      console.error('Error fetching tracking:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!trackingData) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900">Order not found</h2>
          <Link to="/customer/orders" className="mt-4 text-primary-600 hover:text-primary-800">
            Back to orders
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4 sm:p-6 font-sans">
      <div className="max-w-4xl w-full bg-white rounded-2xl shadow-xl border border-slate-100 p-6 sm:p-7 animate-fade-in my-auto">
        {/* Header Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-5 mb-5 border-b border-slate-100 gap-3">
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-xl sm:text-2xl font-bold text-slate-900 leading-tight">Track Your Order</h1>
              <span className="text-xs sm:text-sm font-bold px-2.5 py-0.5 rounded-full bg-primary-50 text-primary-700 border border-primary-200">
                #{trackingData.order_id}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Last updated: {new Date(trackingData.last_updated).toLocaleString()}
            </p>
          </div>
          <div className="flex items-center gap-2 self-start sm:self-center">
            <StatusBadge status={trackingData.current_status} className="text-xs sm:text-sm px-3 py-1 font-bold shadow-xs" />
            <button
              onClick={() => fetchTracking()}
              className="p-1.5 text-slate-500 hover:text-slate-800 hover:bg-slate-100 rounded-lg transition-colors border border-slate-200"
              title="Refresh Tracking"
            >
              <RefreshCw size={15} />
            </button>
          </div>
        </div>

        {/* 2-Column Responsive Card Grid */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-5 mb-5">
          {/* Left Column (5 cols): OTP Security Box & Actions */}
          <div className="md:col-span-5 flex flex-col justify-between space-y-4">
            {/* Delivery OTP Highlight Card */}
            {trackingData.delivery_otp && !['Delivered', 'Cancelled', 'Rejected'].includes(trackingData.current_status) ? (
              <div className="bg-gradient-to-br from-amber-50 to-orange-50 border-2 border-amber-300 rounded-2xl p-4.5 text-center shadow-xs">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-900 uppercase tracking-wider">
                    <svg className="w-4 h-4 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                    </svg>
                    Delivery OTP
                  </span>
                  <button 
                    onClick={() => fetchTracking()}
                    className="p-1 text-amber-700 hover:text-amber-900 hover:bg-amber-100/80 rounded-full transition-colors"
                    title="Refresh OTP"
                  >
                    <RefreshCw size={13} />
                  </button>
                </div>
                <div className="py-2.5 bg-white/70 rounded-xl border border-amber-200/60 my-1">
                  <p className="text-3xl sm:text-4xl font-mono font-black text-amber-950 tracking-[0.25em] select-all">
                    {trackingData.delivery_otp}
                  </p>
                </div>
                <p className="text-xs font-medium text-amber-800 mt-2">
                  Share this code with your delivery executive upon arrival.
                </p>
              </div>
            ) : (
              <div className="bg-slate-50 rounded-xl p-5 border border-slate-200/60 text-center flex flex-col items-center justify-center my-auto">
                <div className="h-12 w-12 rounded-2xl bg-primary-50 text-primary-600 flex items-center justify-center mb-2.5">
                  <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </div>
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1">Status Overview</p>
                <p className="text-base font-bold text-slate-900">{trackingData.current_status}</p>
              </div>
            )}

            {/* Action Buttons */}
            <div className="space-y-2 pt-2">
              <Link
                to={`/customer/orders/${orderId}`}
                className="block w-full text-center bg-primary-600 hover:bg-primary-700 text-white font-semibold py-2.5 px-4 rounded-xl shadow-xs transition duration-150 text-xs sm:text-sm"
              >
                View Order Details
              </Link>
              <Link
                to="/customer/orders"
                className="block w-full text-center bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium py-2 px-3 rounded-lg text-xs transition duration-150"
              >
                Back to Orders
              </Link>
            </div>
          </div>

          {/* Right Column (7 cols): Vertical Stepper Progress */}
          <div className="md:col-span-7 bg-slate-50/70 rounded-xl p-4 sm:p-5 border border-slate-200/60 flex flex-col justify-between">
            <div className="flex items-center justify-between mb-3.5 pb-2 border-b border-slate-200/60">
              <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">Order Progress</h3>
              <span className="text-[11px] font-semibold text-slate-500">
                {trackingData.tracking_stages.filter(s => s.completed).length} of {trackingData.tracking_stages.length} Completed
              </span>
            </div>

            <div className="space-y-2.5">
              {trackingData.tracking_stages.map((stage, index) => {
                const isLast = index === trackingData.tracking_stages.length - 1;
                return (
                  <div key={index} className="flex items-start gap-3">
                    {/* Node & Connecting Connector */}
                    <div className="flex flex-col items-center shrink-0">
                      <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-colors ${
                        stage.completed 
                          ? 'bg-emerald-500 text-white shadow-xs' 
                          : 'bg-slate-200 text-slate-400'
                      }`}>
                        {stage.completed ? (
                          <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                          </svg>
                        ) : (
                          <div className="w-1.5 h-1.5 bg-slate-400 rounded-full" />
                        )}
                      </div>
                      {!isLast && (
                        <div className={`w-0.5 h-5 mt-0.5 ${
                          stage.completed && trackingData.tracking_stages[index + 1]?.completed ? 'bg-emerald-500' : 'bg-slate-200'
                        }`} />
                      )}
                    </div>

                    {/* Stage Name & Status */}
                    <div className="flex-1 flex items-center justify-between pt-0.5">
                      <span className={`text-xs sm:text-sm font-semibold ${
                        stage.completed ? 'text-slate-900' : 'text-slate-400'
                      }`}>
                        {stage.stage}
                      </span>
                      <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${
                        stage.completed 
                          ? 'bg-emerald-50 text-emerald-700 font-semibold' 
                          : 'bg-slate-100 text-slate-400'
                      }`}>
                        {stage.completed ? 'Completed' : 'Pending'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Support Footer */}
        <div className="pt-3 border-t border-slate-100 text-center">
          <p className="text-xs text-slate-500">
            Need assistance with this delivery? Contact us at{' '}
            <a href="mailto:support@mediflow.com" className="text-primary-600 hover:text-primary-800 font-medium">
              support@mediflow.com
            </a>
          </p>
        </div>
      </div>
    </div>
  );
};

export default OrderTracking;
