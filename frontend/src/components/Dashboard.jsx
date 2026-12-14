import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { medicineService } from '../services/medicine.service';
import { salesService } from '../services/sales.service';
import { reportService } from '../services/report.service';
import { useAlert } from '../context/AlertContext';
import StaffNavbar from './common/StaffNavbar';

const Dashboard = () => {
  const { showConfirm } = useAlert();
  const [stats, setStats] = useState({
    total_medicines: 0,
    low_stock_medicines: 0,
    expiring_soon: 0,
    sales_period_total: 0,
    purchases_period_total: 0
  });
  const [loading, setLoading] = useState(true);
  const { showAlert } = useAlert();
  
  // Quick POS State
  const [medicines, setMedicines] = useState([]);
  const [selectedMedicine, setSelectedMedicine] = useState('');
  const [quantity, setQuantity] = useState(1);
  const [customerName, setCustomerName] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);

  const navigate = useNavigate();

  useEffect(() => {
    fetchDashboardStats();
    fetchMedicines();
  }, []);

  const fetchMedicines = async () => {
    try {
      const data = await medicineService.list();
      setMedicines(Array.isArray(data) ? data : []);
    } catch (error) {
      console.error('Error fetching medicines:', error);
    }
  };

  const handlePOSSubmit = async (e) => {
    e.preventDefault();
    setIsProcessing(true);

    try {
      const medicine = medicines.find(m => m.medicine_id === parseInt(selectedMedicine));
      
      if (!medicine) throw new Error('Please select a valid medicine');
      if (quantity > medicine.quantity) throw new Error(`Only ${medicine.quantity} units available in stock`);
      if (quantity <= 0) throw new Error('Quantity must be greater than 0');

      await salesService.create({
        items: [{ medicine_id: parseInt(selectedMedicine), quantity: parseInt(quantity) }],
        customer_name: customerName
      });

      showAlert({ type: 'success', message: 'Sale completed successfully!' });
      
      // Reset form & refresh stats
      setSelectedMedicine('');
      setQuantity(1);
      setCustomerName('');
      fetchMedicines();
      fetchDashboardStats();
    } catch (error) {
      showAlert({ type: 'error', message: error.message || 'Failed to complete sale', title: 'Error' });
    } finally {
      setIsProcessing(false);
    }
  };

  const activeMedicine = medicines.find(m => m.medicine_id === parseInt(selectedMedicine));

  const fetchDashboardStats = async () => {
    try {
      const data = await reportService.getDashboard();
      setStats(data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching dashboard stats:', error);
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    const confirmed = await showConfirm('Are you sure you want to logout from Medi-Flow?', 'Confirm Logout', 'Logout');
    if (confirmed) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      navigate('/');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Navigation */}
      <StaffNavbar activePage="dashboard" />

      {/* Main content */}
      <div className="py-4 sm:py-5">
        <header className="mb-3">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <h1 className="text-xl sm:text-2xl font-bold leading-tight text-gray-900 tracking-tight">Dashboard</h1>
          </div>
        </header>

        <main>
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-4">
            
            {/* Stats Overview: Single 5-Card Responsive Row */}
            <div>
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Overview</h2>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
                {/* Total Medicines */}
                <div className="bg-white p-3 sm:p-3.5 rounded-xl border border-slate-200 shadow-2xs hover:shadow-xs transition">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-primary-100 text-primary-600 rounded-lg flex-shrink-0">
                      <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="text-[11px] font-medium text-slate-500 truncate">Total Medicines</p>
                      <p className="text-lg sm:text-xl font-bold text-slate-900">
                        {loading ? '...' : stats.total_medicines}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Low Stock */}
                <div className="bg-white p-3 sm:p-3.5 rounded-xl border border-slate-200 shadow-2xs hover:shadow-xs transition">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-amber-100 text-amber-600 rounded-lg flex-shrink-0">
                      <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="text-[11px] font-medium text-slate-500 truncate">Low Stock</p>
                      <p className="text-lg sm:text-xl font-bold text-slate-900">
                        {loading ? '...' : stats.low_stock_medicines}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Expiring Soon */}
                <div className="bg-white p-3 sm:p-3.5 rounded-xl border border-slate-200 shadow-2xs hover:shadow-xs transition">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-red-100 text-red-600 rounded-lg flex-shrink-0">
                      <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="text-[11px] font-medium text-slate-500 truncate">Expiring Soon</p>
                      <p className="text-lg sm:text-xl font-bold text-slate-900">
                        {loading ? '...' : stats.expiring_soon}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Sales (30 days) */}
                <div className="bg-white p-3 sm:p-3.5 rounded-xl border border-slate-200 shadow-2xs hover:shadow-xs transition">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-emerald-100 text-emerald-600 rounded-lg flex-shrink-0">
                      <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="text-[11px] font-medium text-slate-500 truncate">Sales (30d)</p>
                      <p className="text-lg sm:text-xl font-bold text-slate-900 truncate">
                        ₹{loading ? '...' : Math.round(stats.sales_period_total || 0).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Purchases (30 days) */}
                <div className="bg-white p-3 sm:p-3.5 rounded-xl border border-slate-200 shadow-2xs hover:shadow-xs transition">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-blue-100 text-blue-600 rounded-lg flex-shrink-0">
                      <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="text-[11px] font-medium text-slate-500 truncate">Purchases (30d)</p>
                      <p className="text-lg sm:text-xl font-bold text-slate-900 truncate">
                        ₹{loading ? '...' : Math.round(stats.purchases_period_total || 0).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Embedded Point of Sale (Quick Checkout) */}
            <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
              <div className="bg-slate-50/80 px-4 py-2.5 border-b border-slate-100 flex items-center justify-between">
                <h3 className="text-xs sm:text-sm font-bold text-slate-800 flex items-center">
                  <svg className="h-4 w-4 mr-1.5 text-primary-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 3h2l.4 2M7 13h10l4-8H5.4M7 13L5.4 5M7 13l-2.293 2.293c-.63.63-.184 1.707.707 1.707H17m0 0a2 2 0 100 4 2 2 0 000-4zm-8 2a2 2 0 11-4 0 2 2 0 014 0z" />
                  </svg>
                  Point of Sale (Quick Checkout)
                </h3>
                <span className="text-[11px] text-slate-400">Fast Retail Billing</span>
              </div>
              
              <div className="p-4 sm:p-5">
                <form onSubmit={handlePOSSubmit} className="space-y-3.5">
                  <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
                    
                    {/* Medicine selection */}
                    <div className="sm:col-span-6">
                      <label htmlFor="medicine" className="block text-xs font-semibold text-slate-700 mb-1">
                        Select Medicine <span className="text-red-500">*</span>
                      </label>
                      <select
                        id="medicine"
                        value={selectedMedicine}
                        onChange={(e) => setSelectedMedicine(e.target.value)}
                        required
                        className="block w-full pl-3 pr-8 py-2 text-xs sm:text-sm border border-slate-300 focus:outline-none focus:ring-2 focus:ring-primary-500 rounded-lg shadow-2xs"
                      >
                        <option value="">Choose medicine...</option>
                        {medicines.map((medicine) => (
                          <option 
                            key={medicine.medicine_id} 
                            value={medicine.medicine_id}
                            disabled={medicine.quantity === 0}
                          >
                            {medicine.name} (Qty: {medicine.quantity}) - ₹{parseFloat(medicine.price).toFixed(2)}
                          </option>
                        ))}
                      </select>
                    </div>

                    {/* Quantity */}
                    <div className="sm:col-span-2">
                      <label htmlFor="quantity" className="block text-xs font-semibold text-slate-700 mb-1">
                        Quantity <span className="text-red-500">*</span>
                      </label>
                      <input
                        type="number"
                        id="quantity"
                        min="1"
                        max={activeMedicine ? activeMedicine.quantity : undefined}
                        value={quantity}
                        onChange={(e) => setQuantity(e.target.value)}
                        required
                        className="block w-full border border-slate-300 rounded-lg shadow-2xs focus:ring-2 focus:ring-primary-500 py-2 px-3 text-xs sm:text-sm"
                      />
                    </div>

                    {/* Customer Name */}
                    <div className="sm:col-span-4">
                      <label htmlFor="customer" className="block text-xs font-semibold text-slate-700 mb-1">
                        Customer Name (Optional)
                      </label>
                      <input
                        type="text"
                        id="customer"
                        value={customerName}
                        onChange={(e) => setCustomerName(e.target.value)}
                        className="block w-full border border-slate-300 rounded-lg shadow-2xs focus:ring-2 focus:ring-primary-500 py-2 px-3 text-xs sm:text-sm"
                        placeholder="Walk-in Customer"
                      />
                    </div>
                  </div>

                  {/* Pricing preview & complete button inline */}
                  <div className="pt-2 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                    <div>
                      {activeMedicine ? (
                        <div className="flex items-center space-x-3 text-xs">
                          <span className="font-bold text-slate-900 text-sm">
                            Total: <span className="text-primary-600 text-base">₹{(parseFloat(activeMedicine.price) * quantity || 0).toFixed(2)}</span>
                          </span>
                          <span className="text-slate-400">|</span>
                          <span className="text-slate-500">Unit: ₹{parseFloat(activeMedicine.price).toFixed(2)}</span>
                          <span className="text-slate-400">|</span>
                          <span className="text-emerald-600 font-semibold">In Stock: {activeMedicine.quantity}</span>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">Select a medicine to view total calculation</span>
                      )}
                    </div>

                    <button
                      type="submit"
                      disabled={isProcessing || !selectedMedicine}
                      className="inline-flex justify-center items-center py-2 px-6 border border-transparent shadow-xs text-xs sm:text-sm font-bold rounded-lg text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                    >
                      {isProcessing ? (
                        <><svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> Processing...</>
                      ) : (
                        'Complete Sale'
                      )}
                    </button>
                  </div>
                </form>
              </div>
            </div>

          </div>
        </main>
      </div>
    </div>
  );
};

export default Dashboard;
