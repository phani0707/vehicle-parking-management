import api from './api';

export async function registerVehicle(payload) {
  const response = await api.post('/api/v1/vehicles/', payload);
  return response.data;
}

export async function listVehicles({ page = 1, pageSize = 20, vehicleType = '' } = {}) {
  const params = { page, page_size: pageSize };
  if (vehicleType) params.vehicle_type = vehicleType;
  const response = await api.get('/api/v1/vehicles/', { params });
  return response.data;
}

export async function searchVehicles({ query, page = 1, pageSize = 20 }) {
  const response = await api.get('/api/v1/vehicles/search', {
    params: { q: query, page, page_size: pageSize },
  });
  return response.data;
}

export async function updateVehicle(vehicleId, payload) {
  const response = await api.put(`/api/v1/vehicles/${vehicleId}`, payload);
  return response.data;
}

export async function deleteVehicle(vehicleId) {
  const response = await api.delete(`/api/v1/vehicles/${vehicleId}`);
  return response.data;
}
