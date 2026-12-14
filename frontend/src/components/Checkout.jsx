import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { cartService } from '../services/cart.service';
import { customerOrderService } from '../services/customerOrder.service';
import { useCustomerStore } from '../stores/customerStore';
import { getUploadUrl } from '../config/env';

const Checkout = () => {
  const [step, setStep] = useState(1);
  const [cartData, setCartData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  
  const [shippingAddress, setShippingAddress] = useState({
    address: '',
    city: '',
    state: '',
    pincode: ''
  });
  
  const [prescriptionFiles, setPrescriptionFiles] = useState([]);
  const navigate = useNavigate();

  useEffect(() => {
    fetchCartAndValidate();
    loadCustomerAddress();
  }, []);

  const fetchCartAndValidate = async () => {
    try {
      setLoading(true);
      const data = await cartService.getCart();
      
      if (!data || data.item_count === 0) {
        navigate('/cart');
        return;
      }
      
      setCartData(data);
    } catch (error) {
      setError('Failed to load cart');
    } finally {
      setLoading(false);
    }
  };

  const loadCustomerAddress = () => {
    const customer = useCustomerStore.getState().customer || {};
    if (customer.address) {
      setShippingAddress({
        address: customer.address || '',
        city: customer.city || '',
        state: customer.state || '',
        pincode: customer.pincode || ''
      });
    }
  };

  const handleAddressChange = (e) => {
    setShippingAddress({
      ...shippingAddress,
      [e.target.name]: e.target.value
    });
  };

  const handleFileChange = (e) => {
    const files = Array.from(e.target.files || []);
    if (files.length === 0) return;

    const allowedTypes = ['image/png', 'image/jpeg', 'image/jpg', 'application/pdf'];
    const validFiles = [];

    for (const file of files) {
      if (!allowedTypes.includes(file.type)) {
        setError(`"${file.name}" has an invalid type. Please upload PNG, JPG, or PDF.`);
        return;
      }
      if (file.size > 5 * 1024 * 1024) {
        setError(`"${file.name}" is too large. Maximum size is 5MB per file.`);
        return;
      }
      validFiles.push(file);
    }

    setPrescriptionFiles(prev => [...prev, ...validFiles]);
    setError('');
    // Clear input value so same files can be re-selected if removed
    e.target.value = '';
  };

  const handleRemoveFile = (indexToRemove) => {
    setPrescriptionFiles(prev => prev.filter((_, idx) => idx !== indexToRemove));
  };

  const handlePlaceOrder = async () => {
    // CRITICAL: Validate prescription upload if Rx items present
    if (cartData.requires_prescription && prescriptionFiles.length === 0) {
      setError('Prescription upload is required for prescription medicines. Please upload at least one page.');
      return;
    }

    setSubmitting(true);
    setError('');

    try {
      // Create FormData for multi-page upload
      const formData = new FormData();
      formData.append('shipping_address', shippingAddress.address);
      formData.append('shipping_city', shippingAddress.city);
      formData.append('shipping_state', shippingAddress.state);
      formData.append('shipping_pincode', shippingAddress.pincode);
      
      prescriptionFiles.forEach((file) => {
        formData.append('prescription', file);
      });

      const response = await customerOrderService.placeOrder(formData);
      
      // Navigate to order confirmation
      navigate('/order-confirmation', { 
        state: { 
          orderId: response.order_id || response.data?.order_id,
          total: response.total || response.data?.total,
          requiresReview: response.requires_prescription_review || response.data?.requires_prescription_review
        } 
      });
    } catch (err) {
      setError(err.response?.data?.message || 'Failed to place order');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 py-3 sm:py-5 px-3 sm:px-6">
      <div className="max-w-5xl mx-auto">
        {/* Header & Compact Stepper */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-4 pb-2.5 border-b border-slate-200 gap-2">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-gray-900 tracking-tight">Checkout</h1>
            <p className="text-xs text-gray-500">Secure 3-step checkout & prescription review</p>
          </div>

          {/* Stepper */}
          <div className="flex items-center space-x-2">
            {[
              { num: 1, label: 'Cart' },
              { num: 2, label: 'Shipping' },
              { num: 3, label: 'Confirm' }
            ].map((s, idx) => (
              <React.Fragment key={s.num}>
                <div 
                  onClick={() => s.num < step && setStep(s.num)}
                  className={`flex items-center space-x-1.5 ${s.num < step ? 'cursor-pointer hover:opacity-80' : ''}`}
                >
                  <div className={`flex items-center justify-center w-6 h-6 rounded-full text-xs font-bold transition-colors ${
                    step === s.num 
                      ? 'bg-primary-600 text-white shadow-sm ring-2 ring-primary-200' 
                      : step > s.num 
                        ? 'bg-emerald-600 text-white' 
                        : 'bg-gray-200 text-gray-500'
                  }`}>
                    {step > s.num ? '✓' : s.num}
                  </div>
                  <span className={`text-xs font-medium ${
                    step === s.num ? 'text-primary-900 font-bold' : step > s.num ? 'text-emerald-700' : 'text-gray-400'
                  }`}>
                    {s.label}
                  </span>
                </div>
                {idx < 2 && (
                  <div className={`w-5 sm:w-8 h-0.5 ${step > s.num ? 'bg-emerald-500' : 'bg-gray-200'}`} />
                )}
              </React.Fragment>
            ))}
          </div>
        </div>

        {error && (
          <div className="mb-3 bg-red-50 border-l-4 border-red-500 p-2.5 rounded-lg flex items-center justify-between">
            <p className="text-xs sm:text-sm text-red-700 font-medium">{error}</p>
            <button 
              type="button" 
              onClick={() => setError('')}
              className="text-red-500 hover:text-red-700 text-xs ml-2 font-bold"
            >
              ✕
            </button>
          </div>
        )}

        {/* Step 1: Review Cart */}
        {step === 1 && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Left: Items list */}
            <div className="lg:col-span-7 bg-white rounded-xl shadow-sm border border-slate-200 p-4 sm:p-5">
              <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-100">
                <h2 className="text-base font-bold text-gray-900">Review Cart Items ({cartData.cart_items.length})</h2>
                <button 
                  type="button" 
                  onClick={() => navigate('/cart')}
                  className="text-xs text-primary-600 hover:underline font-medium"
                >
                  Edit Cart
                </button>
              </div>

              <div className="space-y-2.5 max-h-[360px] overflow-y-auto pr-1">
                {cartData.cart_items.map((item) => (
                  <div key={item.cart_item_id} className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50/70 border border-slate-100 hover:border-slate-200 transition">
                    <div className="flex items-center space-x-3 overflow-hidden">
                      <img
                        src={getUploadUrl(item.image_url) || 'https://via.placeholder.com/64?text=Rx'}
                        alt={item.name}
                        className="h-11 w-11 object-cover rounded-md border border-slate-200 flex-shrink-0"
                        onError={(e) => {
                          e.target.onerror = null;
                          e.target.src = 'https://via.placeholder.com/64?text=Rx';
                        }}
                      />
                      <div className="min-w-0">
                        <h3 className="font-semibold text-xs sm:text-sm text-gray-900 truncate">{item.name}</h3>
                        <p className="text-[11px] text-gray-500 truncate">{item.company || 'Standard'}</p>
                        <div className="flex items-center space-x-2 mt-0.5">
                          <span className="text-[11px] text-slate-600 font-medium">Qty: {item.quantity}</span>
                          {item.product_type === 'Rx' && (
                            <span className="px-1.5 py-0.2 bg-red-100 text-red-700 text-[10px] font-bold rounded">
                              Rx Required
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <div className="text-right pl-3 flex-shrink-0">
                      <p className="font-bold text-xs sm:text-sm text-gray-900">₹{item.subtotal.toFixed(2)}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right: Order Summary & Action */}
            <div className="lg:col-span-5 space-y-3">
              <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4 sm:p-5">
                <h2 className="text-base font-bold text-gray-900 mb-3 pb-2 border-b border-slate-100">Order Summary</h2>
                <div className="space-y-2 text-xs sm:text-sm">
                  <div className="flex justify-between text-gray-600">
                    <span>Items Subtotal:</span>
                    <span className="font-semibold text-gray-900">₹{cartData.total.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-gray-600">
                    <span>Standard Delivery:</span>
                    <span className="text-emerald-600 font-bold">FREE</span>
                  </div>
                  <div className="flex justify-between text-sm sm:text-base font-bold pt-2.5 border-t border-slate-100">
                    <span className="text-gray-900">Total Payable:</span>
                    <span className="text-primary-600">₹{cartData.total.toFixed(2)}</span>
                  </div>
                </div>

                {cartData.requires_prescription && (
                  <div className="mt-3 p-2 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800 flex items-center space-x-1.5">
                    <span className="font-bold">⚠️ Note:</span>
                    <span>Prescription upload will be required in Step 3.</span>
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => setStep(2)}
                  className="mt-4 w-full bg-primary-600 text-white py-2.5 px-4 rounded-lg text-sm font-semibold hover:bg-primary-700 shadow-sm transition flex items-center justify-center space-x-1"
                >
                  <span>Continue to Shipping</span>
                  <span>→</span>
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Step 2: Shipping Address */}
        {step === 2 && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Left: Address form */}
            <div className="lg:col-span-7 bg-white rounded-xl shadow-sm border border-slate-200 p-4 sm:p-5">
              <h2 className="text-base font-bold text-gray-900 mb-3 pb-2 border-b border-slate-100">Delivery Address</h2>
              
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Street Address / Flat / Building <span className="text-red-500">*</span>
                  </label>
                  <textarea
                    name="address"
                    required
                    rows="2"
                    value={shippingAddress.address}
                    onChange={handleAddressChange}
                    className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                    placeholder="e.g. Flat 402, Sunshine Heights, MG Road"
                  />
                </div>

                <div className="grid grid-cols-3 gap-2.5">
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">City</label>
                    <input
                      type="text"
                      name="city"
                      value={shippingAddress.city}
                      onChange={handleAddressChange}
                      className="w-full px-2.5 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                      placeholder="City"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">State</label>
                    <input
                      type="text"
                      name="state"
                      value={shippingAddress.state}
                      onChange={handleAddressChange}
                      className="w-full px-2.5 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                      placeholder="State"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-gray-700 mb-1">Pincode</label>
                    <input
                      type="text"
                      name="pincode"
                      value={shippingAddress.pincode}
                      onChange={handleAddressChange}
                      className="w-full px-2.5 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:outline-none"
                      placeholder="6-digit PIN"
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* Right: Summary and Nav */}
            <div className="lg:col-span-5 space-y-3">
              <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4 sm:p-5">
                <h2 className="text-base font-bold text-gray-900 mb-3 pb-2 border-b border-slate-100">Order Summary</h2>
                <div className="space-y-2 text-xs sm:text-sm">
                  <div className="flex justify-between text-gray-600">
                    <span>Items Total ({cartData.cart_items.length}):</span>
                    <span className="font-semibold text-gray-900">₹{cartData.total.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-gray-600">
                    <span>Delivery:</span>
                    <span className="text-emerald-600 font-bold">FREE</span>
                  </div>
                  <div className="flex justify-between text-sm sm:text-base font-bold pt-2.5 border-t border-slate-100">
                    <span>Total Payable:</span>
                    <span className="text-primary-600">₹{cartData.total.toFixed(2)}</span>
                  </div>
                </div>

                <div className="mt-4 flex space-x-2.5">
                  <button
                    type="button"
                    onClick={() => setStep(1)}
                    className="w-1/3 bg-gray-100 text-gray-700 py-2.5 rounded-lg text-xs sm:text-sm font-semibold hover:bg-gray-200 transition"
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    onClick={() => setStep(3)}
                    disabled={!shippingAddress.address.trim()}
                    className="w-2/3 bg-primary-600 text-white py-2.5 rounded-lg text-xs sm:text-sm font-semibold hover:bg-primary-700 disabled:opacity-50 transition shadow-sm"
                  >
                    Continue to Confirm
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Step 3: Confirm & Prescription Upload */}
        {step === 3 && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* Left Column: Prescription & Shipping Details */}
            <div className="lg:col-span-7 space-y-3">
              {/* Prescription Upload Card */}
              {cartData.requires_prescription && (
                <div className={`bg-white rounded-xl shadow-sm p-4 sm:p-5 border-2 transition-colors ${
                  prescriptionFiles.length > 0 ? 'border-emerald-300 bg-emerald-50/10' : 'border-red-200 bg-red-50/10'
                }`}>
                  {/* Status Banner */}
                  {prescriptionFiles.length > 0 ? (
                    <div className="flex items-start mb-3">
                      <div className="bg-emerald-100 p-1.5 rounded-full mr-2.5 text-emerald-600 mt-0.5 flex-shrink-0">
                        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                        </svg>
                      </div>
                      <div>
                        <h2 className="text-sm sm:text-base font-bold text-emerald-800">Prescription Attached Successfully</h2>
                        <p className="text-xs text-emerald-700">
                          {prescriptionFiles.length} {prescriptionFiles.length === 1 ? 'page' : 'pages'} uploaded. Add more if your prescription has multiple pages.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-start mb-3">
                      <div className="bg-red-100 p-1.5 rounded-full mr-2.5 text-red-600 mt-0.5 flex-shrink-0">
                        <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                      </div>
                      <div>
                        <h2 className="text-sm sm:text-base font-bold text-red-800">Prescription Required</h2>
                        <p className="text-xs text-red-700">
                          Your order contains Schedule H medicines. Upload a valid prescription to place your order.
                        </p>
                      </div>
                    </div>
                  )}

                  {/* Uploaded Files Pill List */}
                  {prescriptionFiles.length > 0 && (
                    <div className="space-y-1.5 max-h-32 overflow-y-auto pr-1 mb-3">
                      {prescriptionFiles.map((file, idx) => (
                        <div 
                          key={idx} 
                          className="flex items-center justify-between bg-white px-3 py-1.5 rounded-lg border border-emerald-200 shadow-2xs hover:border-emerald-300 transition"
                        >
                          <div className="flex items-center space-x-2 overflow-hidden">
                            <span className="bg-emerald-100 text-emerald-800 text-[10px] font-bold px-1.5 py-0.5 rounded flex-shrink-0">
                              Page {idx + 1}
                            </span>
                            <span className="text-xs font-medium text-slate-800 truncate">{file.name}</span>
                            <span className="text-[10px] text-slate-400 flex-shrink-0">({(file.size / 1024).toFixed(0)} KB)</span>
                          </div>
                          <button
                            type="button"
                            onClick={() => handleRemoveFile(idx)}
                            className="text-slate-400 hover:text-red-600 p-0.5 rounded hover:bg-red-50 transition"
                            title="Remove this page"
                          >
                            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                            </svg>
                          </button>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Upload Dropzone / Add Button */}
                  <div>
                    {prescriptionFiles.length === 0 ? (
                      <div className="border-2 border-dashed border-gray-300 rounded-lg p-3 text-center bg-white hover:border-primary-500 transition cursor-pointer">
                        <label className="cursor-pointer block">
                          <svg className="mx-auto h-8 w-8 text-gray-400" stroke="currentColor" fill="none" viewBox="0 0 48 48">
                            <path d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                          </svg>
                          <span className="text-xs font-semibold text-primary-600 hover:text-primary-500">
                            Click to upload prescription files
                          </span>
                          <p className="text-[10px] text-gray-400 mt-0.5">PNG, JPG, PDF up to 5MB (single or multiple pages)</p>
                          <input
                            type="file"
                            multiple
                            accept=".jpg,.jpeg,.png,.pdf"
                            onChange={handleFileChange}
                            className="sr-only"
                          />
                        </label>
                      </div>
                    ) : (
                      <div className="flex items-center justify-between pt-1">
                        <label className="inline-flex items-center px-3 py-1.5 border border-dashed border-primary-500 rounded-lg text-xs font-semibold text-primary-700 bg-primary-50 hover:bg-primary-100 cursor-pointer transition">
                          <svg className="w-3.5 h-3.5 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                          </svg>
                          + Add More Pages
                          <input
                            type="file"
                            multiple
                            accept=".jpg,.jpeg,.png,.pdf"
                            onChange={handleFileChange}
                            className="sr-only"
                          />
                        </label>
                        <button
                          type="button"
                          onClick={() => setPrescriptionFiles([])}
                          className="text-[11px] text-red-600 hover:text-red-800 font-medium underline"
                        >
                          Remove All Pages
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Shipping & Payment Summary Card */}
              <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-3.5 sm:p-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                    <span className="font-bold text-gray-700 block mb-1">📍 Delivering To:</span>
                    <p className="text-gray-600 line-clamp-2">
                      {shippingAddress.address}, {shippingAddress.city} {shippingAddress.pincode}
                    </p>
                  </div>
                  <div className="bg-blue-50/70 p-2.5 rounded-lg border border-blue-100">
                    <span className="font-bold text-blue-900 block mb-1">💵 Payment Mode:</span>
                    <p className="text-blue-800 font-medium">Cash on Delivery (Pay upon delivery)</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Right Column: Order Summary & Place Order Button */}
            <div className="lg:col-span-5 space-y-3">
              <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4 sm:p-5">
                <h2 className="text-base font-bold text-gray-900 mb-3 pb-2 border-b border-slate-100">Order Summary</h2>
                
                <div className="space-y-2 text-xs sm:text-sm">
                  <div className="flex justify-between text-gray-600">
                    <span>Subtotal:</span>
                    <span className="font-semibold text-gray-900">₹{cartData.total.toFixed(2)}</span>
                  </div>
                  <div className="flex justify-between text-gray-600">
                    <span>Delivery:</span>
                    <span className="text-emerald-600 font-bold">FREE</span>
                  </div>
                  <div className="flex justify-between text-base font-bold pt-2.5 border-t border-slate-100">
                    <span className="text-gray-900">Total Payable:</span>
                    <span className="text-primary-600">₹{cartData.total.toFixed(2)}</span>
                  </div>
                </div>

                {cartData.requires_prescription && (
                  <div className="mt-3 p-2 bg-amber-50/80 border border-amber-200/80 rounded-lg text-[11px] text-amber-800">
                    <strong>Note:</strong> Pharmacist will verify your prescription before packaging.
                  </div>
                )}

                {/* Primary Action Buttons */}
                <div className="mt-4 flex space-x-2.5">
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    disabled={submitting}
                    className="w-1/3 bg-gray-100 text-gray-700 py-2.5 rounded-lg text-xs sm:text-sm font-semibold hover:bg-gray-200 disabled:opacity-50 transition"
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    onClick={handlePlaceOrder}
                    disabled={submitting || (cartData.requires_prescription && prescriptionFiles.length === 0)}
                    className="w-2/3 bg-accent-600 text-white py-2.5 rounded-lg text-xs sm:text-sm font-semibold hover:bg-accent-700 disabled:opacity-50 disabled:cursor-not-allowed transition shadow-sm flex items-center justify-center space-x-1.5"
                  >
                    {submitting ? (
                      <>
                        <svg className="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                        </svg>
                        <span>Placing Order...</span>
                      </>
                    ) : (
                      <span>Place Order</span>
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Checkout;
