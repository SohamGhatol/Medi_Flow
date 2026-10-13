import { useQuery } from '@tanstack/react-query';
import { customerOrderService } from '../services/customerOrder.service';
import { QK } from './queryKeys';

export const useCustomerOrders = () =>
  useQuery({
    queryKey: QK.customerOrders,
    queryFn: () => customerOrderService.getOrders(),
  });

export const useCustomerOrder = (orderId) =>
  useQuery({
    queryKey: QK.order(orderId),
    queryFn: () => customerOrderService.getOrderDetails(orderId),
    enabled: Boolean(orderId),
  });
