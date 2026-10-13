import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAlert } from '../context/AlertContext';
import { useMedicines } from '../hooks/useMedicines';
import { usePosCart } from '../hooks/usePosCart';
import { salesService } from '../services/sales.service';
import StaffNavbar from './common/StaffNavbar';

const SalesForm = () => {
  const { showAlert } = useAlert();
  const navigate = useNavigate();

  const { data: medicines = [], isLoading: loading, refetch: refreshMedicines } = useMedicines();
  const { lines, addLine, setQuantity, removeLine, clear, total } = usePosCart();

  const [selectedMedicineId, setSelectedMedicineId] = useState('');
  const [itemQuantity, setItemQuantity] = useState(1);
  const [customerName, setCustomerName] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('Cash');
  const [isProcessing, setIsProcessing] = useState(false);

  const activeMedicine = medicines.find(
    (m) => m.medicine_id === parseInt(selectedMedicineId, 10)
  );

  const handleAddItem = (e) => {
    e.preventDefault();
    if (!activeMedicine) {
      showAlert({ type: 'error', message: 'Please select a valid medicine', title: 'Error' });
      return;
    }

    const qty = parseInt(itemQuantity, 10);
    if (isNaN(qty) || qty <= 0) {
      showAlert({ type: 'error', message: 'Quantity must be at least 1', title: 'Error' });
      return;
    }

    const currentInCart = lines.find((l) => l.medicine.medicine_id === activeMedicine.medicine_id)?.quantity || 0;
    if (currentInCart + qty > activeMedicine.quantity) {
      showAlert({
        type: 'error',
        message: `Only ${activeMedicine.quantity} units available in stock (${currentInCart} already in cart)`,
        title: 'Insufficient Stock'
      });
      return;
    }

    addLine(activeMedicine, qty);
    setSelectedMedicineId('');
    setItemQuantity(1);
  };

  const handleCheckout = async () => {
    if (lines.length === 0) {
      showAlert({ type: 'error', message: 'Please add at least one item to the cart', title: 'Empty Bill' });
      return;
    }

    setIsProcessing(true);
    try {
      const payload = {
        customer_name: customerName.trim() || 'Walk-in Customer',
        payment_method: paymentMethod,
        items: lines.map((l) => ({
          medicine_id: l.medicine.medicine_id,
          quantity: l.quantity,
          price: l.medicine.price
        }))
      };

      const result = await salesService.create(payload);
      showAlert({
        type: 'success',
        message: `Sale #${result.sale_id} completed successfully! Total: ₹${Number(result.total).toFixed(2)}`,
        title: 'Transaction Successful'
      });

      clear();
      setCustomerName('');
      refreshMedicines();
    } catch (err) {
      showAlert({ type: 'error', message: err.message || 'Failed to complete sale', title: 'Checkout Error' });
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <StaffNavbar activePage="sales" />

      <main className="flex-grow py-8 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full">
        <div className="md:grid md:grid-cols-12 md:gap-8">
          
          {/* Left Column: Context & History */}
          <div className="md:col-span-4 lg:col-span-3 space-y-6 mb-6 md:mb-0">
            <div>
              <h2 className="text-2xl font-bold text-slate-900 tracking-tight">Point of Sale</h2>
              <p className="mt-2 text-sm text-slate-500 leading-relaxed">
                Add multiple items to a bill, manage quantities, and process instant customer transactions.
              </p>
            </div>
            
            <div className="bg-primary-50 rounded-xl p-5 border border-primary-100">
              <h3 className="text-xs font-bold text-primary-900 uppercase tracking-wider mb-3">Navigation</h3>
              <button
                onClick={() => navigate('/sales/history')}
                className="w-full flex items-center justify-between bg-white px-4 py-3 border border-primary-200 rounded-lg shadow-sm text-sm font-medium text-primary-700 hover:bg-primary-50 transition-colors focus:outline-none focus:ring-2 focus:ring-primary-500"
              >
                <span className="flex items-center">
                  <svg className="h-5 w-5 mr-2 text-primary-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  View Sales History
                </span>
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>

          {/* Right Column: POS Cart & Item Selector */}
          <div className="md:col-span-8 lg:col-span-9 space-y-6">
            
            {/* Top Card: Add Item Form */}
            <div className="bg-white shadow-sm rounded-2xl border border-slate-200 overflow-hidden">
              <div className="bg-slate-50/80 px-6 py-4 border-b border-slate-200 flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider flex items-center">
                  <svg className="h-4 w-4 mr-2 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                  Add Medicine to Bill
                </h3>
              </div>
              
              <div className="p-6">
                <form onSubmit={handleAddItem} className="grid grid-cols-1 sm:grid-cols-12 gap-4 items-end">
                  {/* Medicine Selector */}
                  <div className="sm:col-span-7">
                    <label htmlFor="medicine" className="block text-xs font-semibold text-slate-700 mb-1">
                      Medicine
                    </label>
                    <select
                      id="medicine"
                      value={selectedMedicineId}
                      onChange={(e) => setSelectedMedicineId(e.target.value)}
                      className="block w-full py-2.5 px-3 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 bg-white shadow-sm"
                      disabled={loading || isProcessing}
                    >
                      <option value="">Select a medicine...</option>
                      {medicines.map((m) => (
                        <option
                          key={m.medicine_id}
                          value={m.medicine_id}
                          disabled={m.quantity <= 0}
                        >
                          {m.name} ({m.company?.name || m.company}) - ₹{Number(m.price).toFixed(2)} {m.quantity <= 0 ? '[OUT OF STOCK]' : `[Stock: ${m.quantity}]`}
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* Quantity */}
                  <div className="sm:col-span-2">
                    <label htmlFor="quantity" className="block text-xs font-semibold text-slate-700 mb-1">
                      Qty
                    </label>
                    <input
                      type="number"
                      id="quantity"
                      min="1"
                      max={activeMedicine ? activeMedicine.quantity : undefined}
                      value={itemQuantity}
                      onChange={(e) => setItemQuantity(e.target.value)}
                      className="block w-full py-2.5 px-3 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 bg-white shadow-sm"
                      disabled={!selectedMedicineId || isProcessing}
                    />
                  </div>

                  {/* Add Button */}
                  <div className="sm:col-span-3">
                    <button
                      type="submit"
                      disabled={!selectedMedicineId || isProcessing}
                      className="w-full py-2.5 px-4 bg-primary-600 hover:bg-primary-700 text-white font-semibold text-sm rounded-xl shadow-sm transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-1.5"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                      </svg>
                      Add to Bill
                    </button>
                  </div>
                </form>
              </div>
            </div>

            {/* Bottom Card: Current Bill & Checkout */}
            <div className="bg-white shadow-sm rounded-2xl border border-slate-200 overflow-hidden">
              <div className="bg-slate-50/80 px-6 py-4 border-b border-slate-200 flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider flex items-center">
                  <svg className="h-4 w-4 mr-2 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
                  </svg>
                  Current Bill Items ({lines.length})
                </h3>
                {lines.length > 0 && (
                  <button
                    onClick={clear}
                    className="text-xs font-semibold text-rose-600 hover:text-rose-700 hover:underline"
                  >
                    Clear Bill
                  </button>
                )}
              </div>

              <div className="p-6">
                {lines.length === 0 ? (
                  <div className="text-center py-10 text-slate-400">
                    <p className="text-sm font-medium">No items added to the bill yet.</p>
                    <p className="text-xs mt-1">Select medicines above to build a transaction.</p>
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-sm">
                      <thead>
                        <tr className="text-slate-500 text-xs uppercase tracking-wider text-left">
                          <th className="py-2.5 px-3">Item</th>
                          <th className="py-2.5 px-3 text-center">Qty</th>
                          <th className="py-2.5 px-3 text-right">Unit Price</th>
                          <th className="py-2.5 px-3 text-right">Subtotal</th>
                          <th className="py-2.5 px-3 text-center">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {lines.map((l) => (
                          <tr key={l.medicine.medicine_id} className="hover:bg-slate-50/60">
                            <td className="py-3 px-3 font-medium text-slate-900">
                              {l.medicine.name}
                            </td>
                            <td className="py-3 px-3 text-center">
                              <input
                                type="number"
                                min="1"
                                max={l.medicine.quantity}
                                value={l.quantity}
                                onChange={(e) => setQuantity(l.medicine.medicine_id, e.target.value)}
                                className="w-16 py-1 px-2 text-center text-sm border border-slate-300 rounded-lg focus:outline-none focus:border-primary-500"
                              />
                            </td>
                            <td className="py-3 px-3 text-right text-slate-600">
                              ₹{Number(l.medicine.price).toFixed(2)}
                            </td>
                            <td className="py-3 px-3 text-right font-semibold text-slate-900">
                              ₹{(Number(l.medicine.price) * l.quantity).toFixed(2)}
                            </td>
                            <td className="py-3 px-3 text-center">
                              <button
                                onClick={() => removeLine(l.medicine.medicine_id)}
                                className="text-slate-400 hover:text-rose-600 p-1"
                                title="Remove item"
                              >
                                &times;
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Checkout Details */}
                <div className="mt-8 pt-6 border-t border-slate-200">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-6">
                    <div>
                      <label htmlFor="customerName" className="block text-xs font-semibold text-slate-700 mb-1">
                        Customer Name
                      </label>
                      <input
                        type="text"
                        id="customerName"
                        placeholder="Walk-in Customer"
                        value={customerName}
                        onChange={(e) => setCustomerName(e.target.value)}
                        className="block w-full py-2.5 px-3 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 bg-white"
                      />
                    </div>
                    <div>
                      <label htmlFor="paymentMethod" className="block text-xs font-semibold text-slate-700 mb-1">
                        Payment Method
                      </label>
                      <select
                        id="paymentMethod"
                        value={paymentMethod}
                        onChange={(e) => setPaymentMethod(e.target.value)}
                        className="block w-full py-2.5 px-3 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 bg-white"
                      >
                        <option value="Cash">Cash</option>
                        <option value="UPI">UPI / QR Code</option>
                        <option value="Card">Debit / Credit Card</option>
                      </select>
                    </div>
                  </div>

                  {/* Summary Footer */}
                  <div className="flex flex-col sm:flex-row justify-between items-center bg-slate-50 p-4 rounded-xl border border-slate-200 gap-4">
                    <div>
                      <span className="text-xs font-bold text-slate-500 uppercase tracking-wider block">Grand Total</span>
                      <span className="text-3xl font-black text-primary-600">
                        ₹{total.toFixed(2)}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={handleCheckout}
                      disabled={isProcessing || lines.length === 0}
                      className="w-full sm:w-auto px-8 py-3.5 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-sm rounded-xl shadow-md transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                    >
                      {isProcessing ? 'Processing Transaction...' : 'Complete Sale'}
                    </button>
                  </div>
                </div>
              </div>
            </div>

          </div>
        </div>
      </main>
    </div>
  );
};

export default SalesForm;
