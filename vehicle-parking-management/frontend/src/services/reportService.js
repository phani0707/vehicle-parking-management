import api from './api';

export async function getDailyReport(reportDate) {
  const params = reportDate ? { report_date: reportDate } : {};
  const response = await api.get('/api/v1/reports/daily', { params });
  return response.data;
}

export async function getWeeklyReport(startDate) {
  const response = await api.get('/api/v1/reports/weekly', {
    params: { start_date: startDate },
  });
  return response.data;
}

export async function getMonthlyReport(year, month) {
  const response = await api.get('/api/v1/reports/monthly', {
    params: { year, month },
  });
  return response.data;
}

export async function getRevenueReport() {
  const response = await api.get('/api/v1/reports/revenue');
  return response.data;
}
