import React, { useCallback, useEffect, useState } from 'react';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import SlotGrid from '../components/dashboard/SlotGrid';
import StatsCard from '../components/dashboard/StatsCard';
import { recordPagePerformance } from '../observability/tracing';
import { getSlotAvailability, listAllSlots } from '../services/parkingService';

export default function ParkingSlotPage() {
  const [summary, setSummary] = useState(null);
  const [slots, setSlots] = useState([]);
  const [floor, setFloor] = useState('1');
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadSlots = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [summaryData, slotsData] = await Promise.all([
        getSlotAvailability(),
        listAllSlots({ floor, status: statusFilter }),
      ]);
      setSummary(summaryData);
      setSlots(slotsData);
    } catch (err) {
      setError(err?.message || 'Failed to load parking slots.');
    } finally {
      setLoading(false);
    }
  }, [floor, statusFilter]);

  useEffect(() => {
    recordPagePerformance('ParkingSlotPage');
    loadSlots();
  }, [loadSlots]);

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Parking Slot Dashboard</h1>
          <p className="page-subtitle">
            Floor 1: 100 Car Slots (C-001 to C-100) • Floor 2: 500 Bike Slots (B-001 to B-500)
          </p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={loadSlots}>
          Refresh
        </button>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {summary && (
        <div className="stats-grid">
          <StatsCard
            title="Car Slots Available"
            value={`${summary.available_car_slots} / ${summary.total_car_slots}`}
            accent="green"
          />
          <StatsCard
            title="Car Slots Occupied"
            value={summary.occupied_car_slots}
            accent="amber"
          />
          <StatsCard
            title="Bike Slots Available"
            value={`${summary.available_bike_slots} / ${summary.total_bike_slots}`}
            accent="blue"
          />
          <StatsCard
            title="Bike Slots Occupied"
            value={summary.occupied_bike_slots}
            accent="purple"
          />
        </div>
      )}

      <div className="card">
        <div className="filter-bar row-between">
          <div className="filter-controls">
            <select
              value={floor}
              onChange={(e) => setFloor(e.target.value)}
              aria-label="Filter by floor"
            >
              <option value="1">Floor 1 — Cars</option>
              <option value="2">Floor 2 — Bikes</option>
              <option value="">All Floors</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by status"
            >
              <option value="">All Statuses</option>
              <option value="available">Available</option>
              <option value="occupied">Occupied</option>
              <option value="maintenance">Maintenance</option>
            </select>
          </div>

          <div className="slot-legend" aria-label="Slot status legend">
            <span className="legend-item">
              <i className="legend-dot legend-available" /> Available
            </span>
            <span className="legend-item">
              <i className="legend-dot legend-occupied" /> Occupied
            </span>
            <span className="legend-item">
              <i className="legend-dot legend-maintenance" /> Maintenance
            </span>
          </div>
        </div>

        {loading ? <LoadingSpinner label="Loading slots..." /> : <SlotGrid slots={slots} />}
      </div>
    </div>
  );
}
