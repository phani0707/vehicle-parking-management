import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import VehicleExitPage from '../../src/pages/VehicleExitPage';
import * as parkingService from '../../src/services/parkingService';

vi.mock('../../src/services/parkingService');

describe('VehicleExitPage', () => {
  it('processes vehicle exit, shows UPI QR, and confirms payment', async () => {
    parkingService.getActiveSessions
      .mockResolvedValueOnce([
        {
          id: 'sess-1',
          registration_number: 'KA01AB1234',
          vehicle_type: 'car',
          slot_number: 'C-001',
          entry_time: '2026-12-07T04:00:00Z',
        },
      ])
      .mockResolvedValueOnce([]);

    parkingService.recordVehicleExit.mockResolvedValue({
      session_id: 'sess-1',
      registration_number: 'KA01AB1234',
      vehicle_type: 'car',
      slot_number: 'C-001',
      entry_time: '2026-12-07T04:00:00Z',
      exit_time: '2026-12-07T05:00:00Z',
      duration_hours: 1.0,
      fee_amount: 50.0,
      fee_currency: 'INR',
      payment_status: 'pending',
      payment_reference: 'PKO-1234567890AB',
      upi_uri: 'upi://pay?pa=parkops@upi&am=50.00&cu=INR',
      upi_qr_data: 'ZmFrZV91cGlfcXI=',
    });

    parkingService.confirmUpiPayment.mockResolvedValue({
      session_id: 'sess-1',
      payment_reference: 'PKO-1234567890AB',
      payment_status: 'paid',
      fee_amount: 50.0,
      fee_currency: 'INR',
    });

    render(<VehicleExitPage />);

    expect(await screen.findByText('KA01AB1234')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /process exit/i }));

    const receipt = await screen.findByTestId('exit-receipt');
    expect(receipt).toHaveTextContent('C-001');
    expect(receipt).toHaveTextContent('50.00');
    expect(receipt).toHaveTextContent('PENDING');
    expect(screen.getByTestId('upi-payment-qr')).toHaveTextContent(/Scan & Pay via UPI/i);

    fireEvent.click(screen.getByRole('button', { name: /confirm upi payment/i }));

    expect(await screen.findByText('PAID')).toBeInTheDocument();
  });
});
