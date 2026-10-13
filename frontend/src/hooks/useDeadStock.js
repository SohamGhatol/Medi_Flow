import { useQuery } from '@tanstack/react-query';
import { deadStockService } from '../services/deadStock.service';
import { QK } from './queryKeys';

export const useDeadStock = (days = 90) =>
  useQuery({
    queryKey: QK.deadStock(days),
    queryFn: () => deadStockService.getAnalysis(days),
  });
