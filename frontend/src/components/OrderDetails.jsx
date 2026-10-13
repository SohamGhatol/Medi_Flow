import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { customerOrderService } from '../services/customerOrder.service';
import CustomerNavbar from './common/CustomerNavbar';
import StatusBadge from './common/StatusBadge';
import { 
  ArrowLeft, Package, Clock, CheckCircle, Truck, 
  MapPin, CreditCard, FileText, ChevronRight, AlertCircle 
} from 'lucide-react';

const OrderDetails = () => {
  const { orderId } = useParams();
  const navigate = useNavigate();
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchOrder();
  }, [orderId]);

  const fetchOrder = async () => {
    try {
      setLoading(true);
      setError('');
      const data = await customerOrderService.getOrderDetails(orderId);
      setOrder(data);
    } catch (err) {
      console.error('Error fetching order details:', err);
      setError('Unable to load order details. Please verify the order number.');
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'Delivered':
        return 'bg-emerald-100 text-emerald-800 border-emerald-200';
      case 'Out for Delivery':
        return 'bg-indigo-100 text-indigo-800 border-indigo-200';
      case 'Processing':
      case 'Approved':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'Pending Review':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'Cancelled':
      case 'Rejected':
        return 'bg-rose-100 text-rose-800 border-rose-200';
      default:
        return 'bg-slate-100 text-slate-800 border-slate-200';
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <CustomerNavbar />

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-6 flex items-center justify-between">
          <button
            onClick={() => navigate('/customer/orders')}
            className="inline-flex items-center text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back to Orders
          </button>

          {order && (
            <Link
              to={`/customer/orders/${order.order_id}/track`}
              className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-xl text-white bg-blue-600 hover:bg-blue-700 shadow-sm transition-all shadow-blue-500/20"
            >
              <Truck className="w-4 h-4 mr-2" />
              Live Track Order
              <ChevronRight className="w-4 h-4 ml-1" />
            </Link>
          )}
        </div>

        {loading ? (
          <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-12 text-center">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-blue-600 border-t-transparent mb-3" />
            <p className="text-slate-500 font-medium">Loading order details...</p>
          </div>
        ) : error ? (
          <div className="bg-white rounded-2xl shadow-sm border border-rose-200 p-8 text-center">
            <AlertCircle className="w-12 h-12 text-rose-500 mx-auto mb-3" />
            <h3 className="text-lg font-semibold text-slate-900 mb-1">Order Not Found</h3>
            <p className="text-slate-500 mb-6">{error}</p>
            <Link
              to="/customer/orders"
              className="inline-flex items-center px-4 py-2 bg-slate-900 text-white rounded-xl text-sm font-medium hover:bg-slate-800"
            >
              Return to Orders List
            </Link>
          </div>
        ) : order ? (
          <div className="space-y-6">
            {/* Order Header Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 sm:p-8">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-6 border-b border-slate-100 gap-4">
                <div>
                  <div className="flex items-center gap-3">
                    <h1 className="text-2xl font-bold text-slate-900">
                      Order #{order.order_id}
                    </h1>
                    <StatusBadge status={order.status} />
                  </div>
                  <p className="text-sm text-slate-500 mt-1">
                    Placed on {new Date(order.order_date).toLocaleDateString(undefined, {
                      year: 'numeric',
                      month: 'long',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit'
                    })}
                  </p>
                </div>

                <div className="text-right sm:text-right">
                  <span className="text-xs text-slate-400 uppercase tracking-wider block">Total Amount</span>
                  <span className="text-2xl font-extrabold text-blue-600">
                    ₹{order.total_amount?.toFixed(2)}
                  </span>
                </div>
              </div>

              {/* Order Metadata Grid */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-6">
                <div className="flex items-start space-x-3">
                  <MapPin className="w-5 h-5 text-slate-400 mt-0.5" />
                  <div>
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Delivery Address</h4>
                    <p className="text-sm font-medium text-slate-800 mt-1">{order.shipping_address}</p>
                    <p className="text-xs text-slate-500">
                      {[order.shipping_city, order.shipping_state, order.shipping_pincode].filter(Boolean).join(', ')}
                    </p>
                  </div>
                </div>

                <div className="flex items-start space-x-3">
                  <CreditCard className="w-5 h-5 text-slate-400 mt-0.5" />
                  <div>
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Payment Details</h4>
                    <p className="text-sm font-medium text-slate-800 mt-1">{order.payment_method || 'Cash on Delivery'}</p>
                    {order.delivery_otp && (
                      <p className="text-xs font-mono font-semibold text-emerald-600 mt-1">
                        Delivery OTP: {order.delivery_otp}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex items-start space-x-3">
                  <FileText className="w-5 h-5 text-slate-400 mt-0.5" />
                  <div>
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Prescription Status</h4>
                    <p className="text-sm font-medium text-slate-800 mt-1">
                      {order.requires_prescription 
                        ? (order.prescription_status || 'Under Review')
                        : 'No Prescription Required'}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Items Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Package className="w-5 h-5 text-slate-500" />
                  <h3 className="font-bold text-slate-900">Ordered Items ({order.items?.length || 0})</h3>
                </div>
              </div>

              <div className="divide-y divide-slate-100">
                {order.items?.map((item, idx) => (
                  <div key={idx} className="p-6 flex items-center justify-between hover:bg-slate-50/50 transition-colors">
                    <div>
                      <h4 className="font-semibold text-slate-900">{item.medicine_name}</h4>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-slate-500">Qty: {item.quantity}</span>
                        <span className="text-xs text-slate-300">•</span>
                        <span className="text-xs text-slate-500">₹{item.unit_price?.toFixed(2)} each</span>
                        {item.product_type === 'Rx' && (
                          <span className="ml-2 inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">
                            Rx Required
                          </span>
                        )}
                      </div>
                    </div>
                    <span className="font-bold text-slate-900 text-base">
                      ₹{item.subtotal?.toFixed(2)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Status History Timeline */}
            {order.history && order.history.length > 0 && (
              <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6">
                <div className="flex items-center space-x-2 mb-4">
                  <Clock className="w-5 h-5 text-slate-500" />
                  <h3 className="font-bold text-slate-900">Order Timeline</h3>
                </div>

                <div className="space-y-4">
                  {order.history.map((h, i) => (
                    <div key={i} className="flex items-start space-x-3 text-sm">
                      <CheckCircle className="w-4 h-4 text-emerald-500 mt-0.5 flex-shrink-0" />
                      <div>
                        <span className="font-semibold text-slate-900">{h.status}</span>
                        {h.notes && <span className="text-slate-500 ml-2">— {h.notes}</span>}
                        <div className="text-xs text-slate-400 mt-0.5">
                          {new Date(h.timestamp).toLocaleString()}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : null}
      </main>
    </div>
  );
};

export default OrderDetails;
