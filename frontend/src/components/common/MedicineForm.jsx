import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { medicineService } from '../../services/medicine.service';
import { adminService } from '../../services/admin.service';
import { useAlert } from '../../context/AlertContext';
import { getUploadUrl } from '../../config/env';

export const MedicineForm = ({ isEdit = false, medicineId = null, initialData = null }) => {
  const { showAlert } = useAlert();
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    name: '',
    company_name: '',
    batch_no: '',
    mfg_date: '',
    exp_date: '',
    quantity: '',
    min_stock: '',
    price: '',
  });

  const [currentImageUrl, setCurrentImageUrl] = useState(null);
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading] = useState(false);
  const [fetchLoading, setFetchLoading] = useState(isEdit && !initialData);

  useEffect(() => {
    fetchCompanies();
    if (isEdit) {
      if (initialData) {
        setFormData({
          name: initialData.name || '',
          company_name: initialData.company || '',
          batch_no: initialData.batch_no || '',
          mfg_date: initialData.mfg_date || '',
          exp_date: initialData.exp_date || '',
          quantity: initialData.quantity ?? '',
          min_stock: initialData.min_stock ?? '',
          price: initialData.price ?? '',
        });
        setCurrentImageUrl(initialData.image_url || null);
      } else if (medicineId) {
        fetchMedicine(medicineId);
      }
    }
  }, [isEdit, medicineId, initialData]);

  const fetchCompanies = async () => {
    try {
      const data = await adminService.getCompanies();
      setCompanies(data || []);
    } catch (error) {
      console.error('Error fetching companies:', error);
    }
  };

  const fetchMedicine = async (id) => {
    try {
      const med = await medicineService.get(id);
      setFormData({
        name: med.name || '',
        company_name: med.company || '',
        batch_no: med.batch_no || '',
        mfg_date: med.mfg_date || '',
        exp_date: med.exp_date || '',
        quantity: med.quantity ?? '',
        min_stock: med.min_stock ?? '',
        price: med.price ?? '',
      });
      setCurrentImageUrl(med.image_url || null);
    } catch (error) {
      console.error('Error fetching medicine:', error);
      showAlert({ type: 'error', message: 'Failed to load medicine details' });
    } finally {
      setFetchLoading(false);
    }
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        showAlert({ type: 'error', message: 'Image must be smaller than 5 MB.' });
        return;
      }
      setImageFile(file);
      setImagePreview(URL.createObjectURL(file));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isEdit) {
        const payload = {
          name: formData.name,
          company_name: formData.company_name,
          batch_no: formData.batch_no,
          mfg_date: formData.mfg_date,
          exp_date: formData.exp_date,
          quantity: parseInt(formData.quantity, 10),
          min_stock: parseInt(formData.min_stock, 10) || 10,
          price: parseFloat(formData.price),
        };

        await medicineService.update(medicineId, payload);

        if (imageFile) {
          const imgForm = new FormData();
          imgForm.append('image', imageFile);
          await medicineService.uploadImage(medicineId, imgForm);
        }

        showAlert({ type: 'success', message: 'Medicine updated successfully!' });
      } else {
        let company = companies.find(
          (c) => c.name.toLowerCase() === formData.company_name.toLowerCase()
        );
        let companyId;
        if (!company) {
          const newComp = await adminService.createCompany({ name: formData.company_name });
          companyId = newComp.company_id;
        } else {
          companyId = company.company_id;
        }

        const payload = {
          name: formData.name,
          company_id: companyId,
          batch_no: formData.batch_no,
          mfg_date: formData.mfg_date,
          exp_date: formData.exp_date,
          quantity: parseInt(formData.quantity, 10),
          min_stock: parseInt(formData.min_stock, 10) || 10,
          price: parseFloat(formData.price),
        };

        const res = await medicineService.create(payload);
        const newMedId = res.medicine_id;

        if (imageFile && newMedId) {
          const imgForm = new FormData();
          imgForm.append('image', imageFile);
          await medicineService.uploadImage(newMedId, imgForm);
        }

        showAlert({ type: 'success', message: 'Medicine added successfully!' });
      }

      navigate('/medicines');
    } catch (error) {
      console.error('Error saving medicine:', error);
      const msg = error.response?.data?.message || error.message || 'Operation failed';
      showAlert({ type: 'error', message: msg });
    } finally {
      setLoading(false);
    }
  };

  if (fetchLoading) {
    return (
      <div className="flex justify-center items-center py-20">
        <div className="w-10 h-10 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin"></div>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 sm:p-8 space-y-6">
        <h2 className="text-lg font-semibold text-slate-900 border-b border-slate-100 pb-3">
          {isEdit ? 'Edit Medicine Details' : 'Basic Information'}
        </h2>

        <div className="grid grid-cols-1 gap-y-6 gap-x-4 sm:grid-cols-6">
          <div className="sm:col-span-3">
            <label className="block text-sm font-medium text-slate-700">Medicine Name *</label>
            <input
              type="text"
              name="name"
              required
              value={formData.name}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              placeholder="e.g. Paracetamol 500mg"
            />
          </div>

          <div className="sm:col-span-3">
            <label className="block text-sm font-medium text-slate-700">Manufacturer / Company *</label>
            <input
              type="text"
              name="company_name"
              required
              list="company-options"
              value={formData.company_name}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              placeholder="e.g. Cipla Ltd"
            />
            <datalist id="company-options">
              {companies.map((c) => (
                <option key={c.company_id} value={c.name} />
              ))}
            </datalist>
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Initial Batch No. *</label>
            <input
              type="text"
              name="batch_no"
              required
              value={formData.batch_no}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              placeholder="e.g. BATCH-001"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Manufacturing Date *</label>
            <input
              type="date"
              name="mfg_date"
              required
              value={formData.mfg_date}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Expiry Date *</label>
            <input
              type="date"
              name="exp_date"
              required
              value={formData.exp_date}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Initial Quantity *</label>
            <input
              type="number"
              name="quantity"
              min="0"
              required
              value={formData.quantity}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              placeholder="0"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Min. Stock Alert</label>
            <input
              type="number"
              name="min_stock"
              min="1"
              value={formData.min_stock}
              onChange={handleChange}
              className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              placeholder="10"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Price (INR) *</label>
            <div className="relative mt-1 rounded-lg shadow-sm">
              <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
                <span className="text-slate-500 sm:text-sm">&#8377;</span>
              </div>
              <input
                type="number"
                step="0.01"
                name="price"
                min="0"
                required
                value={formData.price}
                onChange={handleChange}
                className="block w-full rounded-lg border border-slate-300 pl-7 pr-3 py-2 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                placeholder="0.00"
              />
            </div>
          </div>
        </div>

        {/* Product Image */}
        <div className="border-t border-slate-100 pt-6">
          <label className="block text-sm font-medium text-slate-700 mb-2">Product Image</label>
          <div className="flex items-center gap-6">
            {(imagePreview || currentImageUrl) && (
              <div className="relative w-24 h-24 rounded-xl overflow-hidden border border-slate-200 shrink-0">
                <img
                  src={imagePreview || (currentImageUrl ? getUploadUrl(currentImageUrl) : '')}
                  alt="Preview"
                  className="w-full h-full object-cover"
                />
              </div>
            )}
            <input
              type="file"
              accept="image/*"
              onChange={handleImageChange}
              className="block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100 cursor-pointer"
            />
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex justify-end gap-3 border-t border-slate-100 pt-6">
          <button
            type="button"
            onClick={() => navigate('/medicines')}
            className="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50 transition"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg text-sm font-medium shadow-sm transition disabled:opacity-50"
          >
            {loading ? 'Saving...' : isEdit ? 'Update Medicine' : 'Add Medicine'}
          </button>
        </div>
      </div>
    </form>
  );
};

export default MedicineForm;
