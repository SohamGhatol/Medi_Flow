import { useQuery } from '@tanstack/react-query';
import { shopService } from '../services/shop.service';

const KEY = ['products'];

export const useProducts = (params) =>
  useQuery({
    queryKey: [...KEY, params],
    queryFn: () => shopService.getProducts(params),
  });

export const useProduct = (id) =>
  useQuery({
    queryKey: [...KEY, id],
    queryFn: () => shopService.getProduct(id),
    enabled: Boolean(id),
  });

export const useCategories = () =>
  useQuery({
    queryKey: ['categories'],
    queryFn: () => shopService.getCategories(),
  });
