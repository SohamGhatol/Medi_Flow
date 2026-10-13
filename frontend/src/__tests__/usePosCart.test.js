import { renderHook, act } from '@testing-library/react';
import { usePosCart } from '../hooks/usePosCart';

describe('usePosCart hook', () => {
  const medicineA = { medicine_id: 1, name: 'Paracetamol', price: 10.0, quantity: 100 };
  const medicineB = { medicine_id: 2, name: 'Amoxicillin', price: 25.5, quantity: 50 };

  test('initializes with empty cart and 0 total', () => {
    const { result } = renderHook(() => usePosCart());
    expect(result.current.lines).toEqual([]);
    expect(result.current.total).toBe(0);
  });

  test('adds items and accumulates quantity and total', () => {
    const { result } = renderHook(() => usePosCart());

    act(() => {
      result.current.addLine(medicineA, 2);
    });
    expect(result.current.lines.length).toBe(1);
    expect(result.current.total).toBe(20.0);

    // Adding existing item increments quantity
    act(() => {
      result.current.addLine(medicineA, 3);
    });
    expect(result.current.lines.length).toBe(1);
    expect(result.current.lines[0].quantity).toBe(5);
    expect(result.current.total).toBe(50.0);

    // Adding second item
    act(() => {
      result.current.addLine(medicineB, 2);
    });
    expect(result.current.lines.length).toBe(2);
    expect(result.current.total).toBe(50.0 + 51.0);
  });

  test('adjusts quantity, removes item, and clears cart', () => {
    const { result } = renderHook(() => usePosCart());

    act(() => {
      result.current.addLine(medicineA, 2);
      result.current.addLine(medicineB, 1);
    });

    act(() => {
      result.current.setQuantity(1, 10);
    });
    expect(result.current.lines.find((l) => l.medicine.medicine_id === 1).quantity).toBe(10);

    act(() => {
      result.current.removeLine(1);
    });
    expect(result.current.lines.length).toBe(1);
    expect(result.current.lines[0].medicine.medicine_id).toBe(2);

    act(() => {
      result.current.clear();
    });
    expect(result.current.lines).toEqual([]);
    expect(result.current.total).toBe(0);
  });
});
