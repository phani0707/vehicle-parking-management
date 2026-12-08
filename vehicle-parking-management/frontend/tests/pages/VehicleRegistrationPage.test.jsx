import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import VehicleRegistrationPage from '../../src/pages/VehicleRegistrationPage';
import * as vehicleService from '../../src/services/vehicleService';

vi.mock('../../src/services/vehicleService');

describe('VehicleRegistrationPage', () => {
  it('loads and displays vehicles and registers a new vehicle', async () => {
    vehicleService.listVehicles.mockResolvedValue({
      items: [
        {
          id: 'v1',
          registration_number: 'KA01AB1234',
          vehicle_type: 'car',
          owner_name: 'Aarav',
          owner_phone: '9876543210',
          owner_email: 'aarav@example.com',
          created_at: '2026-12-07T05:00:00Z',
        },
      ],
      total: 1,
      page: 1,
      page_size: 10,
      total_pages: 1,
    });
    vehicleService.registerVehicle.mockResolvedValue({
      id: 'v2',
      registration_number: 'MH12XY9876',
      vehicle_type: 'bike',
      owner_name: 'Priya',
      owner_phone: '9123456780',
    });

    render(<VehicleRegistrationPage />);

    expect(await screen.findByText('KA01AB1234')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/registration number/i), {
      target: { value: 'mh12xy9876' },
    });
    fireEvent.change(screen.getByLabelText(/^vehicle type \*/i), {
      target: { value: 'bike' },
    });
    fireEvent.change(screen.getByLabelText(/owner name/i), {
      target: { value: 'Priya' },
    });
    fireEvent.change(screen.getByLabelText(/owner phone/i), {
      target: { value: '9123456780' },
    });
    fireEvent.click(screen.getByRole('button', { name: /register vehicle/i }));

    await waitFor(() => {
      expect(vehicleService.registerVehicle).toHaveBeenCalledWith({
        registration_number: 'MH12XY9876',
        vehicle_type: 'bike',
        owner_name: 'Priya',
        owner_phone: '9123456780',
        owner_email: null,
      });
    });
  });
});
