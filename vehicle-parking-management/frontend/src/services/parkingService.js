import api from './api';

export async function getSlotAvailability() {
  const response = await api.get('/api/v1/parking/slots');
  return response.data;
}

export async function listAllSlots({ slotType = '', status = '', floor = '' } = {}) {
  const params = {};
  if (slotType) params.slot_type = slotType;
  if (status) params.status = status;
  if (floor) params.floor = floor;
  const response = await api.get('/api/v1/parking/slots/all', { params });
  return response.data;
}

export async function recordVehicleEntry(registrationNumber) {
  const response = await api.post('/api/v1/parking/entry', {
    registration_number: registrationNumber,
  });
  return response.data;
}

export async function recordVehicleExit(sessionId) {
  const response = await api.post(`/api/v1/parking/exit/${sessionId}`);
  return response.data;
}

export async function confirmUpiPayment(sessionId) {
  const response = await api.post(`/api/v1/parking/exit/${sessionId}/confirm-payment`);
  return response.data;
}

export async function getSession(sessionId) {
  const response = await api.get(`/api/v1/parking/sessions/${sessionId}`);
  return response.data;
}

export async function listSessions({
  page = 1,
  pageSize = 20,
  status = '',
  vehicleType = '',
} = {}) {
  const params = { page, page_size: pageSize };
  if (status) params.status = status;
  if (vehicleType) params.vehicle_type = vehicleType;
  const response = await api.get('/api/v1/parking/sessions', { params });
  return response.data;
}

export async function getActiveSessions() {
  const response = await api.get('/api/v1/parking/active');
  return response.data;
}

export async function getTicketBySession(sessionId) {
  const response = await api.get(`/api/v1/parking/ticket/${sessionId}`);
  return response.data;
}
