jest.mock('axios', () => {
  const mockAxios = {
    create: jest.fn(() => mockAxios),
    interceptors: {
      request: { use: jest.fn() },
      response: { use: jest.fn() },
    },
  };
  return mockAxios;
});

import { ApiError } from '../services/httpClient';

describe('httpClient utilities', () => {
  test('ApiError sets name, message, status, code and details', () => {
    const error = new ApiError('Product not found', {
      status: 404,
      code: 'not_found',
      details: { id: 123 },
    });

    expect(error.name).toBe('ApiError');
    expect(error.message).toBe('Product not found');
    expect(error.status).toBe(404);
    expect(error.code).toBe('not_found');
    expect(error.details).toEqual({ id: 123 });
    expect(error instanceof Error).toBe(true);
  });
});
