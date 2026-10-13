import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMedicines, useDeleteMedicine, useAddBatch } from '../hooks/useMedicines';
import StaffNavbar from './common/StaffNavbar';

const MedicineTable = () => {
  const { data: medicines = [], isLoading: loading } = useMedicines();
  const deleteMutation = useDeleteMedicine();
  const addBatchMutation = useAddBatch();
  const [searchTerm, setSearchTerm] = useState('');
  const [filter, setFilter] = useState('all');
  const [batchModalMed, setBatchModalMed] = useState(null);
  const [batchForm, setBatchForm] = useState({
    batch_no: '',
    exp_date: '',
    mfg_date: '',
    quantity: ''
  });
  const navigate = useNavigate();

  const handleEdit = (medicine) => {
    navigate(`/medicines/edit/${medicine.medicine_id}`, { state: { medicine } });
  };

  const handleDeleteClick = (medicine) => {
    deleteMutation.mutate(medicine.medicine_id);
  };

  const filteredMedicines = medicines.filter(medicine => {
    const matchesSearch = medicine.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         medicine.company.toLowerCase().includes(searchTerm.toLowerCase());

    if (filter === 'low_stock') {
      return matchesSearch && medicine.reorder_needed;
    } else if (filter === 'expiring_soon') {
      return matchesSearch && medicine.days_to_expiry <= 30;
    }

    return matchesSearch;
  });

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Navigation */}
      <StaffNavbar activePage="medicines" />

      {/* Main content */}
      <div className="py-10">
        <header>
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex justify-between items-center">
              <h1 className="text-3xl font-bold leading-tight text-gray-900">Medicine Inventory</h1>
              <button
                onClick={() => navigate('/medicines/add')}
                className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none"
              >
                Add Medicine
              </button>
            </div>
          </div>
        </header>
        <main>
          <div className="max-w-7xl mx-auto sm:px-6 lg:px-8">
            {/* Search and filter */}
            <div className="px-4 py-6 sm:px-0">
              <div className="flex flex-col sm:flex-row justify-between gap-4 mb-6">
                <div className="flex-1">
                  <input
                    type="text"
                    placeholder="Search medicines..."
                    className="block w-full pl-3 pr-10 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </div>
                <div>
                  <select
                    className="block w-full pl-3 pr-10 py-2 border border-gray-300 rounded-md leading-5 bg-white focus:outline-none focus:ring-1 focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                  >
                    <option value="all">All Medicines</option>
                    <option value="low_stock">Low Stock</option>
                    <option value="expiring_soon">Expiring Soon</option>
                  </select>
                </div>
              </div>

              {/* Medicine table */}
              <div className="flex flex-col">
                <div className="-my-2 overflow-x-auto sm:-mx-6 lg:-mx-8">
                  <div className="py-2 align-middle inline-block min-w-full sm:px-6 lg:px-8">
                    <div className="shadow overflow-hidden border-b border-gray-200 sm:rounded-lg">
                      <table className="min-w-full divide-y divide-gray-200">
                        <thead className="bg-gray-50">
                          <tr>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Medicine
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Category & Type
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Company
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Batch No
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Expiry Date
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Quantity
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Price
                            </th>
                            <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Status
                            </th>
                            <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                              Actions
                            </th>
                          </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-200">
                          {loading ? (
                            <tr>
                              <td colSpan="9" className="px-6 py-4 whitespace-nowrap text-center text-sm text-gray-500">
                                Loading medicines...
                              </td>
                            </tr>
                          ) : filteredMedicines.length === 0 ? (
                            <tr>
                              <td colSpan="9" className="px-6 py-4 whitespace-nowrap text-center text-sm text-gray-500">
                                No medicines found
                              </td>
                            </tr>
                          ) : (
                            filteredMedicines.map((medicine) => (
                              <tr key={medicine.medicine_id}>
                                <td className="px-6 py-4 whitespace-nowrap">
                                  <div className="text-sm font-medium text-gray-900">{medicine.name}</div>
                                  {medicine.generic_name && (
                                    <div className="text-xs text-gray-500">{medicine.generic_name}</div>
                                  )}
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap">
                                  <div className="text-sm text-gray-900">{medicine.category || 'Uncategorized'}</div>
                                  <div className="text-xs text-gray-500">{medicine.product_type}</div>
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap">
                                  <div className="text-sm text-gray-900">{medicine.company}</div>
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                                  {medicine.batch_no}
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap">
                                  <div className="text-sm text-gray-900">
                                    {new Date(medicine.exp_date).toLocaleDateString()}
                                  </div>
                                  <div className={`text-xs ${medicine.days_to_expiry <= 30 ? 'text-red-600' : 'text-gray-500'}`}>
                                    {medicine.days_to_expiry > 0 
                                      ? `${medicine.days_to_expiry} days left` 
                                      : 'Expired'}
                                  </div>
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap">
                                  <div className="text-sm text-gray-900">{medicine.quantity}</div>
                                  {medicine.quantity <= medicine.min_stock && (
                                    <div className="text-xs text-red-600">Low stock</div>
                                  )}
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                                  ₹{medicine.price.toFixed(2)}
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap">
                                  {medicine.days_to_expiry <= 30 ? (
                                    <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-red-100 text-red-800">
                                      Expiring Soon
                                    </span>
                                  ) : medicine.quantity <= medicine.min_stock ? (
                                    <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-yellow-100 text-yellow-800">
                                      Low Stock
                                    </span>
                                  ) : (
                                    <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800">
                                      In Stock
                                    </span>
                                  )}
                                </td>
                                <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium space-x-2">
                                  <button
                                    onClick={() => {
                                      setBatchModalMed(medicine);
                                      setBatchForm({
                                        batch_no: '',
                                        exp_date: '',
                                        mfg_date: '',
                                        quantity: ''
                                      });
                                    }}
                                    className="inline-flex items-center px-2 py-1 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 rounded text-xs font-semibold border border-emerald-200 transition"
                                    title="Add new stock batch with different expiry"
                                  >
                                    + Stock
                                  </button>
                                  <button
                                    onClick={() => handleEdit(medicine)}
                                    className="text-primary-600 hover:text-primary-900 inline-block align-middle"
                                  >
                                    <svg className="h-5 w-5 inline" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                                    </svg>
                                  </button>
                                  <button
                                    onClick={() => handleDeleteClick(medicine)}
                                    className="text-red-600 hover:text-red-900 inline-block align-middle"
                                  >
                                    <svg className="h-5 w-5 inline" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                                    </svg>
                                  </button>
                                </td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>

      {/* Add New Stock Batch Modal */}
      {batchModalMed && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 animate-fade-in">
            <div className="flex justify-between items-center mb-4">
              <div>
                <h3 className="text-lg font-bold text-gray-900">Add Stock Batch</h3>
                <p className="text-xs text-gray-500 font-medium">{batchModalMed.name}</p>
              </div>
              <button 
                onClick={() => setBatchModalMed(null)}
                className="text-gray-400 hover:text-gray-600 text-2xl font-bold leading-none"
              >
                &times;
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                addBatchMutation.mutate({
                  id: batchModalMed.medicine_id,
                  payload: {
                    batch_no: batchForm.batch_no,
                    exp_date: batchForm.exp_date,
                    mfg_date: batchForm.mfg_date || null,
                    quantity: parseInt(batchForm.quantity)
                  }
                }, {
                  onSuccess: () => setBatchModalMed(null)
                });
              }}
              className="space-y-4"
            >
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Batch Number <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. BCH-2026-09"
                  value={batchForm.batch_no}
                  onChange={(e) => setBatchForm({ ...batchForm, batch_no: e.target.value })}
                  className="w-full px-3 py-2 border rounded-md text-sm focus:ring-1 focus:ring-primary-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Mfg Date
                  </label>
                  <input
                    type="date"
                    value={batchForm.mfg_date}
                    onChange={(e) => setBatchForm({ ...batchForm, mfg_date: e.target.value })}
                    className="w-full px-3 py-2 border rounded-md text-sm focus:ring-1 focus:ring-primary-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Expiry Date <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="date"
                    required
                    value={batchForm.exp_date}
                    onChange={(e) => setBatchForm({ ...batchForm, exp_date: e.target.value })}
                    className="w-full px-3 py-2 border rounded-md text-sm focus:ring-1 focus:ring-primary-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Quantity (Units) <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  min="1"
                  required
                  placeholder="e.g. 100"
                  value={batchForm.quantity}
                  onChange={(e) => setBatchForm({ ...batchForm, quantity: e.target.value })}
                  className="w-full px-3 py-2 border rounded-md text-sm focus:ring-1 focus:ring-primary-500"
                />
              </div>

              <div className="flex justify-end space-x-3 pt-3 border-t">
                <button
                  type="button"
                  onClick={() => setBatchModalMed(null)}
                  className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-md"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={addBatchMutation.isPending}
                  className="px-4 py-2 text-sm font-semibold text-white bg-primary-600 hover:bg-primary-700 rounded-md disabled:opacity-50"
                >
                  {addBatchMutation.isPending ? 'Adding...' : 'Add Stock Batch'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};

export default MedicineTable;
