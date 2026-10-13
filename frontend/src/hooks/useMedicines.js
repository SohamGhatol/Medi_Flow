import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { medicineService } from '../services/medicine.service';
import { useAlert } from '../context/AlertContext';

const KEY = ['medicines'];

export const useMedicines = (filters) =>
  useQuery({
    queryKey: [...KEY, filters],
    queryFn: () => medicineService.list(filters),
  });

export const useDeleteMedicine = () => {
  const qc = useQueryClient();
  const { showAlert, showConfirm } = useAlert();

  return useMutation({
    mutationFn: async (id) => {
      const confirmed = await showConfirm(
        'Are you sure you want to delete this medicine? This cannot be undone.',
        'Delete Medicine',
        'Delete'
      );
      if (!confirmed) return null;
      return medicineService.remove(id);
    },
    onSuccess: (res) => {
      if (res !== null) {
        qc.invalidateQueries({ queryKey: KEY });
        showAlert({ type: 'success', message: 'Medicine removed successfully', title: 'Deleted' });
      }
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.response?.data?.message || err.message, title: 'Error' }),
  });
};

export const useAddBatch = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: ({ id, payload }) => medicineService.addBatch(id, payload),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: KEY });
      showAlert({ type: 'success', message: res?.message || 'New stock batch added successfully!' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.response?.data?.message || err.message || 'Failed to add batch' }),
  });
};
