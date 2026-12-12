import React, { useCallback, useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Pagination from '../components/common/Pagination';
import TicketDisplay from '../components/parking/TicketDisplay';
import VehicleForm from '../components/vehicles/VehicleForm';
import VehicleTable from '../components/vehicles/VehicleTable';
import { usePagination } from '../hooks/usePagination';
import { recordPagePerformance } from '../observability/tracing';
import { recordVehicleEntry } from '../services/parkingService';
import { registerAndCheckIn } from '../utils/registerAndCheckIn';
import {
  deleteVehicle,
  listVehicles,
  registerVehicle,
  searchVehicles,
  updateVehicle,
} from '../services/vehicleService';

export default function VehicleRegistrationPage() {
  const [vehicles, setVehicles] = useState([]);
  const [editingVehicle, setEditingVehicle] = useState(null);
  const [checkedInTicket, setCheckedInTicket] = useState(null);
  const [checkingInId, setCheckingInId] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [vehicleTypeFilter, setVehicleTypeFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const { page, pageSize, total, totalPages, setPage, updateMeta, resetPage } =
    usePagination(1, 10);

  const loadVehicles = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = searchQuery.trim()
        ? await searchVehicles({ query: searchQuery.trim(), page, pageSize })
        : await listVehicles({ page, pageSize, vehicleType: vehicleTypeFilter });
      setVehicles(data.items);
      updateMeta(data);
    } catch (err) {
      setError(err?.message || 'Failed to load vehicles.');
    } finally {
      setLoading(false);
    }
  }, [page, pageSize, searchQuery, vehicleTypeFilter]);

  useEffect(() => {
    recordPagePerformance('VehicleRegistrationPage');
    loadVehicles();
  }, [loadVehicles]);

  const handleSubmit = async (payload) => {
    setSubmitting(true);
    setError('');
    try {
      if (editingVehicle) {
        await updateVehicle(editingVehicle.id, payload);
        toast.success('Vehicle updated successfully.');
        setEditingVehicle(null);
      } else {
        await registerVehicle(payload);
        toast.success('Vehicle registered successfully.');
      }
      await loadVehicles();
      return true;
    } catch (err) {
      setError(err?.message || 'Could not save vehicle.');
      return false;
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterAndCheckIn = async (payload) => {
    setSubmitting(true);
    setError('');
    try {
      const entryResult = await registerAndCheckIn(payload);
      setCheckedInTicket(entryResult.ticket);
      toast.success(
        `Registered & checked into slot ${entryResult.session.slot_number}`
      );
      await loadVehicles();
      return true;
    } catch (err) {
      setError(err?.message || 'Could not register and check in vehicle.');
      return false;
    } finally {
      setSubmitting(false);
    }
  };

  const handleQuickCheckIn = async (vehicle) => {
    if (checkingInId) return;
    setCheckingInId(vehicle.id);
    setError('');
    try {
      const entryResult = await recordVehicleEntry(vehicle.registration_number);
      setCheckedInTicket(entryResult.ticket);
      toast.success(
        `Allocated slot ${entryResult.session.slot_number} for ${vehicle.registration_number}`
      );
    } catch (err) {
      setError(err?.message || 'Could not check in vehicle.');
    } finally {
      setCheckingInId(null);
    }
  };

  const handleDelete = async (vehicle) => {
    setError('');
    try {
      await deleteVehicle(vehicle.id);
      toast.success(`Removed ${vehicle.registration_number}`);
      await loadVehicles();
    } catch (err) {
      setError(err?.message || 'Could not delete vehicle.');
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Vehicle Registration</h1>
          <p className="page-subtitle">
            Register cars and bikes, or register & check in immediately without switching tabs
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {checkedInTicket && (
        <div className="ticket-drawer">
          <div className="row-between">
            <h3>Active Check-In Ticket</h3>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setCheckedInTicket(null)}
            >
              Dismiss Ticket
            </button>
          </div>
          <TicketDisplay ticket={checkedInTicket} />
        </div>
      )}

      <VehicleForm
        initialVehicle={editingVehicle}
        onSubmit={handleSubmit}
        onRegisterAndCheckIn={handleRegisterAndCheckIn}
        onCancel={() => setEditingVehicle(null)}
        submitting={submitting}
      />

      <div className="card">
        <div className="filter-bar">
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              resetPage();
            }}
            placeholder="Search by registration # or owner name..."
            aria-label="Search vehicles"
          />
          <select
            value={vehicleTypeFilter}
            onChange={(e) => {
              setVehicleTypeFilter(e.target.value);
              resetPage();
            }}
            disabled={Boolean(searchQuery.trim())}
            aria-label="Filter by vehicle type"
          >
            <option value="">All Types</option>
            <option value="car">Cars Only</option>
            <option value="bike">Bikes Only</option>
          </select>
        </div>

        {loading ? (
          <LoadingSpinner label="Loading vehicles..." />
        ) : (
          <>
            <VehicleTable
              vehicles={vehicles}
              onEdit={setEditingVehicle}
              onDelete={handleDelete}
              onCheckIn={handleQuickCheckIn}
              checkingInId={checkingInId}
            />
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
