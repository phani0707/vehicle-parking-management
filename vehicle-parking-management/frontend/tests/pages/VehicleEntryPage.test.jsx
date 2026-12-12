import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import VehicleEntryPage from '../../src/pages/VehicleEntryPage';
import * as parkingService from '../../src/services/parkingService';
import * as vehicleService from '../../src/services/vehicleService';

vi.mock('../../src/services/parkingService');
vi.mock('../../src/services/vehicleService');

describe('VehicleEntryPage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('opens inline registration when vehicle is not found and checks in immediately', async () => {
    const notFoundErr = new Error('Vehicle not found.');
    notFoundErr.status = 404;
    notFoundErr.errorCode = 'NOT_FOUND';

    parkingService.recordVehicleEntry
      .mockRejectedValueOnce(notFoundErr)
      .mockResolvedValueOnce({
        session: {
          id: 'sess-new',
          registration_number: 'KA09NN1234',
          vehicle_type: 'car',
          slot_number: 'C-002',
        },
        ticket: {
          ticket_number: 'TKT-20261209-00002',
          session_id: 'sess-new',
          registration_number: 'KA09NN1234',
          vehicle_type: 'car',
          slot_number: 'C-002',
          floor: '1',
          entry_time: '2026-12-09T06:00:00Z',
          qr_code_data: 'ZmFrZV9xcg==',
        },
      });

    vehicleService.registerVehicle.mockResolvedValue({
      id: 'veh-new',
      registration_number: 'KA09NN1234',
      vehicle_type: 'car',
      owner_name: 'Kiran',
      owner_phone: '9876501234',
    });

    render(<VehicleEntryPage />);

    fireEvent.change(screen.getByLabelText(/vehicle registration number/i), {
      target: { value: 'ka09nn1234' },
    });
    fireEvent.click(screen.getByRole('button', { name: /check in & generate ticket/i }));

    const inlineSection = await screen.findByTestId('inline-register-section');
    expect(inlineSection).toHaveTextContent('KA09NN1234');

    fireEvent.change(screen.getByLabelText(/owner name/i), {
      target: { value: 'Kiran' },
    });
    fireEvent.change(screen.getByLabelText(/owner phone/i), {
      target: { value: '9876501234' },
    });
    fireEvent.click(screen.getByRole('button', { name: /register & check in/i }));

    await waitFor(() => {
      expect(vehicleService.registerVehicle).toHaveBeenCalledWith({
        registration_number: 'KA09NN1234',
        vehicle_type: 'car',
        owner_name: 'Kiran',
        owner_phone: '9876501234',
        owner_email: null,
      });
    });

    const ticket = await screen.findByTestId('parking-ticket');
    expect(ticket).toHaveTextContent('TKT-20261209-00002');
    expect(ticket).toHaveTextContent('C-002');
  });

  it('keeps entered details when check-in fails and retries without re-registering', async () => {
    const notFoundErr = Object.assign(new Error('Vehicle not found.'), {
      status: 404,
      errorCode: 'NOT_FOUND',
    });
    const noSlotErr = Object.assign(new Error('No parking slot available for car.'), {
      status: 409,
      errorCode: 'SLOT_UNAVAILABLE',
    });
    const alreadyRegisteredErr = Object.assign(new Error('Already registered.'), {
      status: 409,
      errorCode: 'CONFLICT',
    });

    parkingService.recordVehicleEntry
      .mockRejectedValueOnce(notFoundErr)
      .mockRejectedValueOnce(noSlotErr)
      .mockResolvedValueOnce({
        session: { id: 's-1', registration_number: 'KA09NN1234', slot_number: 'C-007' },
        ticket: {
          ticket_number: 'TKT-20261212-ABCDEF123456',
          session_id: 's-1',
          registration_number: 'KA09NN1234',
          vehicle_type: 'car',
          slot_number: 'C-007',
          floor: '1',
          entry_time: '2026-12-12T06:00:00Z',
          qr_code_data: 'ZmFrZV9xcg==',
        },
      });
    vehicleService.registerVehicle
      .mockResolvedValueOnce({ id: 'veh-new' })
      .mockRejectedValueOnce(alreadyRegisteredErr);

    render(<VehicleEntryPage />);

    fireEvent.change(screen.getByLabelText(/vehicle registration number/i), {
      target: { value: 'KA09NN1234' },
    });
    fireEvent.click(screen.getByRole('button', { name: /check in & generate ticket/i }));
    await screen.findByTestId('inline-register-section');

    fireEvent.change(screen.getByLabelText(/owner name/i), { target: { value: 'Kiran' } });
    fireEvent.change(screen.getByLabelText(/owner phone/i), {
      target: { value: '9876501234' },
    });
    fireEvent.click(screen.getByRole('button', { name: /register & check in/i }));

    // First attempt: registered, but no slot free. The typed details must survive.
    expect(await screen.findByText(/no parking slot available/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/owner name/i)).toHaveValue('Kiran');
    expect(screen.getByLabelText(/owner phone/i)).toHaveValue('9876501234');

    // Retry: registration now returns 409, which must not block the check-in.
    fireEvent.click(screen.getByRole('button', { name: /register & check in/i }));

    const ticket = await screen.findByTestId('parking-ticket');
    expect(ticket).toHaveTextContent('C-007');
    expect(vehicleService.registerVehicle).toHaveBeenCalledTimes(2);
    expect(parkingService.recordVehicleEntry).toHaveBeenCalledTimes(3);
  });
});
