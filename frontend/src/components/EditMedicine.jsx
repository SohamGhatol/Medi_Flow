import React from 'react';
import { useParams, useLocation } from 'react-router-dom';
import StaffNavbar from './common/StaffNavbar';
import MedicineForm from './common/MedicineForm';

const EditMedicine = () => {
  const { id } = useParams();
  const location = useLocation();
  const initialData = location.state?.medicine;

  return (
    <div className="min-h-screen bg-slate-50">
      <StaffNavbar activePage="medicines" />
      <div className="max-w-4xl mx-auto py-10 px-4 sm:px-6 lg:px-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-slate-900">Edit Medicine</h1>
          <p className="text-sm text-slate-500">Update medicine specifications, pricing, and details.</p>
        </div>
        <MedicineForm isEdit={true} medicineId={id} initialData={initialData} />
      </div>
    </div>
  );
};

export default EditMedicine;
