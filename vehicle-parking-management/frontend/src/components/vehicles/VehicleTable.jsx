import React from 'react';
import { FiEdit2, FiLogIn, FiTrash2 } from 'react-icons/fi';
import { formatDateTime } from '../../utils/formatters';

export default function VehicleTable({
  vehicles,
  onEdit,
  onDelete,
  onCheckIn = null,
  checkingInId = null,
}) {
  if (!vehicles || vehicles.length === 0) {
    return (
      <div className="empty-state">
        <p>No registered vehicles found.</p>
      </div>
    );
  }

  return (
    <div className="table-responsive">
      <table className="data-table">
        <thead>
          <tr>
            <th>Registration #</th>
            <th>Type</th>
            <th>Owner Name</th>
            <th>Phone</th>
            <th>Email</th>
            <th>Registered At</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {vehicles.map((vehicle) => (
            <tr key={vehicle.id}>
              <td className="mono-cell">{vehicle.registration_number}</td>
              <td>
                <span className={`badge badge-${vehicle.vehicle_type}`}>
                  {vehicle.vehicle_type.toUpperCase()}
                </span>
              </td>
              <td>{vehicle.owner_name}</td>
              <td>{vehicle.owner_phone}</td>
              <td>{vehicle.owner_email || '—'}</td>
              <td>{formatDateTime(vehicle.created_at)}</td>
              <td className="actions-cell">
                {onCheckIn && (
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onCheckIn(vehicle)}
                    disabled={checkingInId !== null}
                    aria-label={`Check In ${vehicle.registration_number}`}
                  >
                    <FiLogIn /> Check In
                  </button>
                )}
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => onEdit(vehicle)}
                  aria-label={`Edit ${vehicle.registration_number}`}
                >
                  <FiEdit2 /> Edit
                </button>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  onClick={() => onDelete(vehicle)}
                  aria-label={`Delete ${vehicle.registration_number}`}
                >
                  <FiTrash2 /> Delete
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
