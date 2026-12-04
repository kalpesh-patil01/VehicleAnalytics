import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 10000,
});

export const getVehicleEvents = async () => {
  const response = await api.get('/vehicle-events/');
  return response.data;
};

export const getAnalyticsSummary = async () => {
  const response = await api.get('/analytics/summary/');
  return response.data;
};

export default api;
