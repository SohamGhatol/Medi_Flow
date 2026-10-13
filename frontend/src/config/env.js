const required = (name, fallback = '') => {
  const value = process.env[name] || fallback;
  if (!value) throw new Error(`Missing env var ${name}`);
  return value;
};

export const ENV = Object.freeze({
  API_BASE_URL: required('REACT_APP_API_BASE_URL', process.env.NODE_ENV === 'production' ? '' : 'http://localhost:5000/api'),
  UPLOADS_BASE_URL: required('REACT_APP_UPLOADS_BASE_URL', process.env.NODE_ENV === 'production' ? '' : 'http://localhost:5000/uploads'),
});

export const getUploadUrl = (path) => {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  const cleanPath = path.replace(/^\/?(uploads\/)?/, '');
  return `${ENV.UPLOADS_BASE_URL}/${cleanPath}`;
};
