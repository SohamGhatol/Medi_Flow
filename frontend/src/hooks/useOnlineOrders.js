import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { staffOrderService } from '../services/staffOrder.service';
import { useAlert } from '../context/AlertContext';

const KEY = ['onlineOrders'];

export const useOnlineOrders = (filters) =>
  useQuery({
    queryKey: [...KEY, filters],
    queryFn: () => staffOrderService.list(filters),
  });

export const useOnlineOrder = (id) =>
  useQuery({
    queryKey: [...KEY, id],
    queryFn: () => staffOrderService.get(id),
    enabled: Boolean(id),
  });

export const useUpdateOrderStatus = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: ({ id, payload }) => staffOrderService.updateStatus(id, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: KEY });
      showAlert({ type: 'success', message: 'Order status updated successfully' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.message || 'Failed to update order status' }),
  });
};

export const useReviewPrescription = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: ({ id, payload }) => staffOrderService.reviewPrescription(id, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: KEY });
      showAlert({ type: 'success', message: 'Prescription review saved' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.message || 'Prescription review failed' }),
  });
};
