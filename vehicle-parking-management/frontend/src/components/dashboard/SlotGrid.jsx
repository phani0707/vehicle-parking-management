import React from 'react';
import { FLOOR_LABELS } from '../../utils/constants';

export default function SlotGrid({ slots }) {
  if (!slots || slots.length === 0) {
    return (
      <div className="empty-state">
        <p>No parking slots match the selected filters.</p>
      </div>
    );
  }

  return (
    <div className="slot-grid" role="list" aria-label="Parking slots">
      {slots.map((slot) => (
        <div
          key={slot.id}
          role="listitem"
          className={`slot-tile slot-tile-${slot.status}`}
          title={`${slot.slot_number} • ${FLOOR_LABELS[slot.floor] || `Floor ${slot.floor}`} • ${slot.status}`}
        >
          <span className="slot-number">{slot.slot_number}</span>
          <span className="slot-meta">
            {slot.slot_type.toUpperCase()} • F{slot.floor}
          </span>
          <span className="slot-status-badge">{slot.status}</span>
        </div>
      ))}
    </div>
  );
}
