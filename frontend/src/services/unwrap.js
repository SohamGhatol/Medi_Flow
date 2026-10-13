export const unwrap = (res) => {
  if (res && res.data !== undefined) {
    if ('success' in res.data && 'data' in res.data) {
      return res.data.data;
    }
    return res.data;
  }
  return res;
};
