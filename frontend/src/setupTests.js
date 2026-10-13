import '@testing-library/jest-dom';

jest.mock('axios', () => {
  const mockAxiosInstance = {
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
    patch: jest.fn(),
    interceptors: {
      request: { use: jest.fn(), eject: jest.fn() },
      response: { use: jest.fn(), eject: jest.fn() },
    },
  };
  const mockAxios = {
    ...mockAxiosInstance,
    create: jest.fn(() => mockAxiosInstance),
    isAxiosError: jest.fn((e) => Boolean(e?.isAxiosError)),
  };
  return {
    __esModule: true,
    default: mockAxios,
    ...mockAxios,
  };
});
