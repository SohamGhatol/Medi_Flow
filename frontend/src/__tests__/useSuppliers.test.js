import React from 'react';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useSuppliers } from '../hooks/useSuppliers';
import { supplierService } from '../services/supplier.service';

jest.mock('../services/supplier.service');

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });
  return ({ children }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('useSuppliers hook', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches and returns supplier list successfully', async () => {
    const mockSuppliers = [
      { supplier_id: 1, name: 'Sun Pharma', contact: '9988776655' },
      { supplier_id: 2, name: 'Cipla Ltd', contact: '9911223344' },
    ];
    supplierService.list.mockResolvedValue(mockSuppliers);

    const { result } = renderHook(() => useSuppliers({ active_only: true }), {
      wrapper: createWrapper(),
    });

    // Initially loading
    expect(result.current.isLoading).toBe(true);

    // Wait for resolution
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(result.current.data).toEqual(mockSuppliers);
    expect(supplierService.list).toHaveBeenCalledWith({ active_only: true });
  });

  it('handles service errors cleanly', async () => {
    supplierService.list.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useSuppliers(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error?.message).toBe('Network error');
  });
});
