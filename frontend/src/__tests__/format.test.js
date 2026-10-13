import { formatCurrency, formatDate, formatDateTime } from '../utils/format';

describe('format utilities', () => {
  test('formatCurrency formats Indian Rupee correctly', () => {
    const formatted = formatCurrency(1250.5);
    expect(formatted).toMatch(/1,250\.50/);
  });

  test('formatCurrency handles 0 or null cleanly', () => {
    expect(formatCurrency(0)).toMatch(/0\.00/);
    expect(formatCurrency(null)).toMatch(/0\.00/);
  });

  test('formatDate returns localized string or hyphen', () => {
    expect(formatDate(null)).toBe('-');
    expect(formatDate('')).toBe('-');
    const res = formatDate('2026-10-13');
    expect(res).not.toBe('-');
  });

  test('formatDateTime returns formatted date time', () => {
    expect(formatDateTime(null)).toBe('-');
    const res = formatDateTime('2026-10-13T10:30:00Z');
    expect(res).not.toBe('-');
  });
});
