import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { cartService } from '../services/cart.service';
import { useCustomerStore } from '../stores/customerStore';
import { useAlert } from '../context/AlertContext';

const KEY = ['cart'];

export const useCart = () => {
  const setCartCount = useCustomerStore((s) => s.setCartCount);
  return useQuery({
    queryKey: KEY,
    queryFn: async () => {
      const data = await cartService.getCart();
      if (data && Array.isArray(data.items)) {
        setCartCount(data.items.length);
      }
      return data;
    },
  });
};

export const useAddToCart = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: (payload) => cartService.addToCart(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: KEY });
      showAlert({ type: 'success', message: 'Item added to cart!' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.message || 'Failed to add item to cart' }),
  });
};

export const useUpdateCartQuantity = () => {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: ({ id, quantity }) => cartService.updateQuantity(id, quantity),
    onSuccess: () => qc.invalidateQueries({ queryKey: KEY }),
  });
};

export const useRemoveCartItem = () => {
  const qc = useQueryClient();
  const { showAlert } = useAlert();

  return useMutation({
    mutationFn: (id) => cartService.removeItem(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: KEY });
      showAlert({ type: 'info', message: 'Item removed from cart' });
    },
    onError: (err) =>
      showAlert({ type: 'error', message: err.message || 'Failed to remove item' }),
  });
};
