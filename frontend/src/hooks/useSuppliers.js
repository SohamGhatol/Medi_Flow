import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { supplierService } from '../services/supplier.service';
import { QK } from './queryKeys';
import { useAlert } from '../context/AlertContext';

export const useSuppliers = (params) =>
  useQuery({
    queryKey: [...QK.suppliers, params],
    queryFn: () => supplierService.list(params),
  });

export const useSupplier = (id) =>
  useQuery({
    queryKey: [...QK.suppliers, id],
    queryFn: () => supplierService.get(id),
    enabled: Boolean(id),
  });

export const useCreateSupplier = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: (payload) => supplierService.create(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: QK.suppliers });
      showAlert({ type: 'success', message: 'Supplier created successfully' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.message || 'Failed to create supplier' }),
  });
};
