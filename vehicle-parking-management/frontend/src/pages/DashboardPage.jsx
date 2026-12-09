import React, { useCallback, useEffect, useState } from 'react';
import { FiActivity, FiCheckCircle, FiDollarSign, FiGrid, FiRefreshCw, FiTruck } from 'react-icons/fi';
import { Link } from 'react-router-dom';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatsCard from '../components/dashboard/StatsCard';
import { recordPagePerformance } from '../observability/tracing';
import { getActiveSessions, getSlotAvailability } from '../services/parkingService';
import { getRevenueReport } from '../services/reportService';
import { formatCurrency, formatDateTime } from '../utils/formatters';

export default function DashboardPage() {
  const [availability, setAvailability] = useState(null);
  const [revenue, setRevenue] = useState(null);
  const [activeSessions, setActiveSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [slotsData, revenueData, activeData] = await Promise.all([
        getSlotAvailability(),
        getRevenueReport(),
        getActiveSessions(),
      ]);
      setAvailability(slotsData);
      setRevenue(revenueData);
      setActiveSessions(activeData);
    } catch (err) {
      setError(err?.message || 'Failed to load dashboard metrics.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    recordPagePerformance('DashboardPage');
    fetchDashboard();
  }, [fetchDashboard]);

  if (loading) return <LoadingSpinner label="Loading parking dashboard..." />;

  const overallPct = availability?.total_slots
    ? (availability.total_occupied / availability.total_slots) * 100
    : 0;
  const carPct = availability?.total_car_slots
    ? (availability.occupied_car_slots / availability.total_car_slots) * 100
    : 0;
  const bikePct = availability?.total_bike_slots
    ? (availability.occupied_bike_slots / availability.total_bike_slots) * 100
    : 0;

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Admin Dashboard</h1>
          <p className="page-subtitle">
            Live capacity across Floor 1 (Cars) and Floor 2 (Bikes)
          </p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={fetchDashboard}
          >
            <FiRefreshCw /> Refresh
          </button>
          <Link to="/entry" className="btn btn-primary">
            + Vehicle Entry
          </Link>
          <Link to="/exit" className="btn btn-secondary">
            Process Exit
          </Link>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {availability && (
        <div className="stats-grid">
          <StatsCard
            title="Total Available Slots"
            value={`${availability.total_available} / ${availability.total_slots}`}
            subtitle={`${availability.total_occupied} currently occupied`}
            accent="blue"
            icon={FiGrid}
            progress={overallPct}
          />
          <StatsCard
            title="Floor 1 — Car Slots"
            value={`${availability.available_car_slots} / ${availability.total_car_slots}`}
            subtitle={`${availability.occupied_car_slots} occupied • ₹50/hr`}
            accent="green"
            icon={FiTruck}
            progress={carPct}
          />
          <StatsCard
            title="Floor 2 — Bike Slots"
            value={`${availability.available_bike_slots} / ${availability.total_bike_slots}`}
            subtitle={`${availability.occupied_bike_slots} occupied • ₹30/hr`}
            accent="purple"
            icon={FiCheckCircle}
            progress={bikePct}
          />
          <StatsCard
            title="Total Revenue"
            value={formatCurrency(revenue?.total_revenue ?? 0, revenue?.currency)}
            subtitle={`${revenue?.total_transactions ?? 0} completed transactions`}
            accent="amber"
            icon={FiDollarSign}
          />
        </div>
      )}

      <div className="card">
        <div className="card-header row-between">
          <div className="row-inline">
            <FiActivity className="section-icon" aria-hidden="true" />
            <h3>Active Parking Sessions ({activeSessions.length})</h3>
          </div>
          <Link to="/history" className="text-link">
            View Full History →
          </Link>
        </div>
        {activeSessions.length === 0 ? (
          <div className="empty-state">
            <p>No active parking sessions right now.</p>
          </div>
        ) : (
          <div className="table-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Registration #</th>
                  <th>Type</th>
                  <th>Slot</th>
                  <th>Entry Time</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {activeSessions.slice(0, 10).map((session) => (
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
                      <span className="badge badge-active">ACTIVE</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
