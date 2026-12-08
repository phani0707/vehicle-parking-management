import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import ErrorAlert from '../../src/components/common/ErrorAlert';
import Pagination from '../../src/components/common/Pagination';
import StatsCard from '../../src/components/dashboard/StatsCard';
import SlotGrid from '../../src/components/dashboard/SlotGrid';
import TicketDisplay from '../../src/components/parking/TicketDisplay';

describe('Common & Domain Components', () => {
  it('renders and dismisses ErrorAlert', () => {
    const onDismiss = vi.fn();
    render(<ErrorAlert message="Slot unavailable" onDismiss={onDismiss} />);
    expect(screen.getByRole('alert')).toHaveTextContent('Slot unavailable');
    fireEvent.click(screen.getByRole('button', { name: /dismiss error/i }));
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });

  it('handles Pagination buttons properly', () => {
    const onPageChange = vi.fn();
    render(
      <Pagination page={1} totalPages={3} total={30} onPageChange={onPageChange} />
    );
    expect(screen.getByText(/Page 1 of 3/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /previous/i })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: /next/i }));
    expect(onPageChange).toHaveBeenCalledWith(2);
  });

  it('renders StatsCard title and value', () => {
    render(
      <StatsCard title="Floor 1 — Car Slots" value="95 / 100" subtitle="5 occupied" />
    );
    expect(screen.getByText('Floor 1 — Car Slots')).toBeInTheDocument();
    expect(screen.getByText('95 / 100')).toBeInTheDocument();
  });

  it('renders SlotGrid tiles', () => {
    const slots = [
      { id: '1', slot_number: 'C-001', slot_type: 'car', floor: '1', status: 'available' },
      { id: '2', slot_number: 'B-001', slot_type: 'bike', floor: '2', status: 'occupied' },
    ];
    render(<SlotGrid slots={slots} />);
    expect(screen.getByText('C-001')).toBeInTheDocument();
    expect(screen.getByText('B-001')).toBeInTheDocument();
  });

  it('renders TicketDisplay with QR image and details', () => {
    const ticket = {
      ticket_number: 'TKT-20261207-00001',
      session_id: 'abc-123',
      registration_number: 'KA01AB1234',
      vehicle_type: 'car',
      slot_number: 'C-001',
      floor: '1',
      entry_time: '2026-12-07T05:00:00Z',
      qr_code_data: 'ZmFrZV9xcg==',
    };
    render(<TicketDisplay ticket={ticket} />);
    expect(screen.getByTestId('parking-ticket')).toHaveTextContent('TKT-20261207-00001');
    expect(screen.getByAltText(/QR Code for ticket/i)).toBeInTheDocument();
    expect(screen.getByText('Floor 1 (Cars)')).toBeInTheDocument();
  });
});
