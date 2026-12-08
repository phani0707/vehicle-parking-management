import React from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { FLOOR_LABELS } from '../../utils/constants';
import { formatDateTime } from '../../utils/formatters';

export default function TicketDisplay({ ticket }) {
  if (!ticket) return null;

  const fallbackPayload = JSON.stringify({
    ticket_number: ticket.ticket_number,
    session_id: ticket.session_id,
    registration_number: ticket.registration_number,
    slot_number: ticket.slot_number,
    floor: ticket.floor,
  });

  return (
    <div className="card ticket-card" data-testid="parking-ticket">
      <div className="ticket-header">
        <span className="ticket-tag">PARKING TICKET</span>
        <strong className="mono-cell">{ticket.ticket_number}</strong>
      </div>

      <div className="ticket-body">
        <div className="ticket-qr">
          {ticket.qr_code_data ? (
            <img
              src={`data:image/png;base64,${ticket.qr_code_data}`}
              alt={`QR Code for ticket ${ticket.ticket_number}`}
              className="ticket-qr-img"
            />
          ) : (
            <QRCodeSVG value={fallbackPayload} size={160} />
          )}
        </div>

        <dl className="ticket-details">
          <div>
            <dt>Vehicle</dt>
            <dd className="mono-cell">{ticket.registration_number}</dd>
          </div>
          <div>
            <dt>Type</dt>
            <dd>{ticket.vehicle_type?.toUpperCase()}</dd>
          </div>
          <div>
            <dt>Slot</dt>
            <dd className="mono-cell">{ticket.slot_number}</dd>
          </div>
          <div>
            <dt>Floor</dt>
            <dd>{FLOOR_LABELS[ticket.floor] || `Floor ${ticket.floor}`}</dd>
          </div>
          <div>
            <dt>Entry Time</dt>
            <dd>{formatDateTime(ticket.entry_time)}</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
