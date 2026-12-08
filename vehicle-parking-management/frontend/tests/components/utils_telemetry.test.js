import { describe, expect, it } from 'vitest';
import {
  recordApiFailure,
  recordFrontendError,
  recordPagePerformance,
} from '../../src/observability/tracing';
import { formatCurrency, formatDurationHours } from '../../src/utils/formatters';
import { validateLoginForm, validateVehicleForm } from '../../src/utils/validators';

describe('Utils & Telemetry', () => {
  it('formats INR currency properly', () => {
    const formatted = formatCurrency(150, 'INR');
    expect(formatted).toContain('150.00');
  });

  it('formats parking duration hours cleanly', () => {
    expect(formatDurationHours(1.5)).toBe('1h 30m');
    expect(formatDurationHours(2)).toBe('2h');
  });

  it('validates login form inputs', () => {
    const errors = validateLoginForm({ username: 'ab', password: '123' });
    expect(errors.username).toBeTruthy();
    expect(errors.password).toBeTruthy();
    expect(
      validateLoginForm({ username: 'admin', password: 'Admin@123456' })
    ).toEqual({});
  });

  it('validates vehicle registration form inputs', () => {
    const errors = validateVehicleForm({
      registration_number: '',
      vehicle_type: 'car',
      owner_name: '',
      owner_phone: '123',
      owner_email: 'bad-email',
    });
    expect(errors.registration_number).toBeTruthy();
    expect(errors.owner_name).toBeTruthy();
    expect(errors.owner_phone).toBeTruthy();
    expect(errors.owner_email).toBeTruthy();
  });

  it('records frontend error, api failure, and page performance spans without throwing', () => {
    expect(() =>
      recordFrontendError(new Error('Test UI error'), { route: '/entry' })
    ).not.toThrow();
    expect(() => recordApiFailure('POST', '/api/v1/parking/entry', 409)).not.toThrow();
    expect(() => recordPagePerformance('DashboardPage')).not.toThrow();
  });
});
