export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const APP_ENV = import.meta.env.VITE_APP_ENV || 'development';
export const APP_VERSION = import.meta.env.VITE_APP_VERSION || '1.0.0';

export const PARKING_RATES = {
  car: 50,
  bike: 30,
};

export const FLOOR_LABELS = {
  '1': 'Floor 1 (Cars)',
  '2': 'Floor 2 (Bikes)',
};

export const FEE_CURRENCY = 'INR';

export const SLOT_STATUS_LABELS = {
  available: 'Available',
  occupied: 'Occupied',
  maintenance: 'Maintenance',
};
