import React, { useCallback, useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import Pagination from '../components/common/Pagination';
import VehicleForm from '../components/vehicles/VehicleForm';
import VehicleTable from '../components/vehicles/VehicleTable';
import { usePagination } from '../hooks/usePagination';
import { recordPagePerformance } from '../observability/tracing';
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
    } catch (err) {
      setError(err?.message || 'Could not save vehicle.');
    } finally {
      setSubmitting(false);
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
            Register cars and bikes or search existing customer records
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <VehicleForm
        initialVehicle={editingVehicle}
        onSubmit={handleSubmit}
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
