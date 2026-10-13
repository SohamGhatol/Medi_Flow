import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { replenishmentService } from '../services/replenishment.service';
import { QK } from './queryKeys';
import { useAlert } from '../context/AlertContext';

export const useReplenishmentSuggestions = () =>
  useQuery({
    queryKey: QK.replenishment,
    queryFn: () => replenishmentService.getSuggestions(),
  });

export const useCreateReplenishmentOrders = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: (suggestions) => replenishmentService.createOrders(suggestions),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: QK.replenishment });
      showAlert({ type: 'success', message: 'Replenishment purchase orders created successfully' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.message || 'Failed to create replenishment orders' }),
  });
};
