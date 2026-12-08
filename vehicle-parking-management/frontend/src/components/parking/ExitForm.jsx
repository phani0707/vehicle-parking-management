import React from 'react';
import { formatDateTime } from '../../utils/formatters';

export default function ExitForm({
  activeSessions,
  onProcessExit,
  processingId = null,
}) {
  if (!activeSessions || activeSessions.length === 0) {
    return (
      <div className="card empty-state">
        <p>No vehicles are currently parked inside the facility.</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <h3>Currently Parked Vehicles ({activeSessions.length})</h3>
      </div>
      <div className="table-responsive">
        <table className="data-table">
          <thead>
            <tr>
              <th>Registration #</th>
              <th>Type</th>
              <th>Slot</th>
              <th>Entry Time</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {activeSessions.map((session) => (
              <tr key={session.id}>
                <td className="mono-cell">{session.registration_number}</td>
                <td>
                  <span className={`badge badge-${session.vehicle_type}`}>
                    {session.vehicle_type.toUpperCase()}
                  </span>
                </td>
                <td className="mono-cell">{session.slot_number}</td>
                <td>{formatDateTime(session.entry_time)}</td>
                <td>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={processingId === session.id}
                    onClick={() => onProcessExit(session.id)}
                  >
                    {processingId === session.id
                      ? 'Calculating Fee...'
                      : 'Process Exit'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
