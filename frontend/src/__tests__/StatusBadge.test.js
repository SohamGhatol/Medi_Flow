import React from 'react';
import { render, screen } from '@testing-library/react';
import StatusBadge from '../components/common/StatusBadge';

describe('StatusBadge component', () => {
  test('renders status text', () => {
    render(<StatusBadge status="Delivered" />);
    expect(screen.getByText('Delivered')).toBeInTheDocument();
  });

  test('renders Unknown fallback when status is null', () => {
    render(<StatusBadge status={null} />);
    expect(screen.getByText('Unknown')).toBeInTheDocument();
  });

  test('applies appropriate CSS classes for Approved', () => {
    const { container } = render(<StatusBadge status="Approved" />);
    expect(container.firstChild).toHaveClass('bg-emerald-100');
  });

  test('applies appropriate CSS classes for Pending Review', () => {
    const { container } = render(<StatusBadge status="Pending Review" />);
    expect(container.firstChild).toHaveClass('bg-yellow-100');
  });
});
