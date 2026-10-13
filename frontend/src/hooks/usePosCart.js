import { useMemo, useState, useCallback } from 'react';

export const usePosCart = () => {
  const [lines, setLines] = useState([]); // [{ medicine, quantity }]

  const addLine = useCallback((medicine, quantity = 1) => {
    setLines((prev) => {
      const existing = prev.find((l) => l.medicine.medicine_id === medicine.medicine_id);
      if (existing) {
        return prev.map((l) =>
          l.medicine.medicine_id === medicine.medicine_id
            ? { ...l, quantity: l.quantity + quantity }
            : l
        );
      }
      return [...prev, { medicine, quantity }];
    });
  }, []);

  const setQuantity = useCallback((id, quantity) => {
    const qty = parseInt(quantity, 10);
    if (isNaN(qty) || qty <= 0) return;
    setLines((prev) =>
      prev.map((l) => (l.medicine.medicine_id === id ? { ...l, quantity: qty } : l))
    );
  }, []);

  const removeLine = useCallback((id) => {
    setLines((prev) => prev.filter((l) => l.medicine.medicine_id !== id));
  }, []);

  const clear = useCallback(() => setLines([]), []);

  const total = useMemo(
    () => lines.reduce((sum, l) => sum + Number(l.medicine.price || 0) * l.quantity, 0),
    [lines]
  );

  return { lines, addLine, setQuantity, removeLine, clear, total };
};
