import React from 'react';
import StaffNavbar from './common/StaffNavbar';
import MedicineForm from './common/MedicineForm';

const AddMedicine = () => {
  return (
    <div className="min-h-screen bg-slate-50">
      <StaffNavbar activePage="medicines" />
      <div className="max-w-4xl mx-auto py-10 px-4 sm:px-6 lg:px-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-slate-900">Add New Medicine</h1>
          <p className="text-sm text-slate-500">Record a new medicine into the inventory system.</p>
        </div>
        <MedicineForm isEdit={false} />
      </div>
    </div>
  );
};

export default AddMedicine;
