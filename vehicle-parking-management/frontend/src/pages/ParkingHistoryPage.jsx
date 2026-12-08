import React, { useCallback, useEffect, useState } from 'react';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Pagination from '../components/common/Pagination';
import TicketDisplay from '../components/parking/TicketDisplay';
import { usePagination } from '../hooks/usePagination';
import { recordPagePerformance } from '../observability/tracing';
import { getTicketBySession, listSessions } from '../services/parkingService';
import { formatCurrency, formatDateTime } from '../utils/formatters';

export default function ParkingHistoryPage() {
  const [sessions, setSessions] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [vehicleTypeFilter, setVehicleTypeFilter] = useState('');
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const { page, pageSize, total, totalPages, setPage, updateMeta, resetPage } =
    usePagination(1, 15);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await listSessions({
        page,
        pageSize,
        status: statusFilter,
        vehicleType: vehicleTypeFilter,
      });
      setSessions(data.items);
      updateMeta(data);
    } catch (err) {
      setError(err?.message || 'Failed to load parking history.');
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, statusFilter, vehicleTypeFilter]);

  useEffect(() => {
    recordPagePerformance('ParkingHistoryPage');
    loadHistory();
  }, [loadHistory]);

  const handleViewTicket = async (sessionId) => {
    setError('');
    try {
      const ticket = await getTicketBySession(sessionId);
      setSelectedTicket(ticket);
    } catch (err) {
      setError(err?.message || 'Could not load parking ticket.');
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Parking History</h1>
          <p className="page-subtitle">
            Browse completed and active sessions, fees, and QR tickets
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {selectedTicket && (
        <div className="ticket-drawer">
          <div className="row-between">
            <h3>Ticket Details</h3>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setSelectedTicket(null)}
            >
              Close Ticket
            </button>
          </div>
          <TicketDisplay ticket={selectedTicket} />
        </div>
      )}

      <div className="card">
        <div className="filter-bar">
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              resetPage();
            }}
            aria-label="Filter by session status"
          >
            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="completed">Completed</option>
          </select>

          <select
            value={vehicleTypeFilter}
            onChange={(e) => {
              setVehicleTypeFilter(e.target.value);
              resetPage();
            }}
            aria-label="Filter by vehicle type"
          >
            <option value="">All Vehicle Types</option>
            <option value="car">Car</option>
            <option value="bike">Bike</option>
          </select>
        </div>

        {loading ? (
          <LoadingSpinner label="Loading parking history..." />
        ) : sessions.length === 0 ? (
          <div className="empty-state">
            <p>No parking sessions match the selected filters.</p>
          </div>
        ) : (
          <>
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Registration #</th>
                    <th>Type</th>
                    <th>Slot</th>
                    <th>Entry Time</th>
                    <th>Exit Time</th>
                    <th>Fee</th>
                    <th>Status</th>
                    <th>Ticket</th>
                  </tr>
                </thead>
                <tbody>
                  {sessions.map((session) => (
                    <tr key={session.id}>
                      <td className="mono-cell">{session.registration_number}</td>
                      <td>
                        <span className={`badge badge-${session.vehicle_type}`}>
                          {session.vehicle_type.toUpperCase()}
                        </span>
                      </td>
                      <td className="mono-cell">{session.slot_number}</td>
                      <td>{formatDateTime(session.entry_time)}</td>
                      <td>{formatDateTime(session.exit_time)}</td>
                      <td>
                        {session.fee_amount !== null
                          ? formatCurrency(session.fee_amount, session.fee_currency)
                          : '—'}
                      </td>
                      <td>
                        <span className={`badge badge-${session.status}`}>
                          {session.status.toUpperCase()}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleViewTicket(session.id)}
                        >
                          View QR
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              page={page}
              totalPages={totalPages}
              total={total}
              onPageChange={setPage}
            />
          </>
        )}
      </div>
    </div>
  );
}
