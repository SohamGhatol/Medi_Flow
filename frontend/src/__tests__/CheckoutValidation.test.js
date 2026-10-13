import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import Checkout from '../components/Checkout';
import { cartService } from '../services/cart.service';
import { useCustomerStore } from '../stores/customerStore';

jest.mock('../services/cart.service');
jest.mock('../services/customerOrder.service');

describe('Checkout prescription validation', () => {
  const mockRxCart = {
    item_count: 1,
    total: 150.0,
    requires_prescription: true,
    cart_items: [
      {
        cart_item_id: 1,
        medicine_id: 10,
        name: 'Amoxicillin 500mg',
        company: 'Health Lab',
        quantity: 2,
        subtotal: 150.0,
        product_type: 'Rx',
      },
    ],
  };

  beforeEach(() => {
    jest.clearAllMocks();
    useCustomerStore.setState({
      token: 'valid-token',
      customer: {
        customer_id: 1,
        name: 'Alice',
        address: '123 Health Ave',
        city: 'Mumbai',
        state: 'MH',
        pincode: '400001',
      },
    });
  });

  it('disables Place Order button and shows warning when cart requires prescription and no file is uploaded', async () => {
    cartService.getCart.mockResolvedValue(mockRxCart);

    const { container } = render(
      <MemoryRouter>
        <Checkout />
      </MemoryRouter>
    );

    // Wait for cart data to load (Step 1)
    await waitFor(() => {
      expect(screen.getByText('Amoxicillin 500mg')).toBeInTheDocument();
    });

    // Step 1 -> Step 2
    fireEvent.click(screen.getByRole('button', { name: /Continue to Shipping/i }));

    // Step 2 -> Step 3
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Continue/i })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));

    // Step 3: Verify Prescription Required banner is visible
    await waitFor(() => {
      expect(screen.getByText(/Prescription Required/i)).toBeInTheDocument();
      expect(
        screen.getByText(/Your cart contains prescription medicines/i)
      ).toBeInTheDocument();
    });

    // Verify Place Order button is disabled
    const placeOrderBtn = screen.getByRole('button', { name: /Place Order/i });
    expect(placeOrderBtn).toBeDisabled();

    // Upload a valid prescription PDF
    const fileInput = container.querySelector('input[type="file"]');
    const validPdf = new File(['%PDF-1.4 sample data'], 'prescription.pdf', { type: 'application/pdf' });
    fireEvent.change(fileInput, { target: { files: [validPdf] } });

    // Verify button becomes enabled and success header displays
    await waitFor(() => {
      expect(screen.getByText(/Prescription Added Successfully/i)).toBeInTheDocument();
      expect(placeOrderBtn).not.toBeDisabled();
    });
  });

  it('rejects invalid file types in prescription upload', async () => {
    cartService.getCart.mockResolvedValue(mockRxCart);

    const { container } = render(
      <MemoryRouter>
        <Checkout />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Amoxicillin 500mg')).toBeInTheDocument();
    });

    // Navigate to step 3
    fireEvent.click(screen.getByRole('button', { name: /Continue to Shipping/i }));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Continue/i })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }));

    await waitFor(() => {
      expect(screen.getByText(/Prescription Required/i)).toBeInTheDocument();
    });

    // Upload an invalid .exe file
    const fileInput = container.querySelector('input[type="file"]');
    expect(fileInput).toBeInTheDocument();

    const badFile = new File(['bad-content'], 'malicious.exe', { type: 'application/x-msdownload' });
    fireEvent.change(fileInput, { target: { files: [badFile] } });

    await waitFor(() => {
      expect(screen.getByText(/has an invalid type/i)).toBeInTheDocument();
    });
  });
});
