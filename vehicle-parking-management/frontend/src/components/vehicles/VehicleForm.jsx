import React, { useEffect, useState } from 'react';
import { validateVehicleForm } from '../../utils/validators';

const EMPTY_FORM = {
  registration_number: '',
  vehicle_type: 'car',
  owner_name: '',
  owner_phone: '',
  owner_email: '',
};

export default function VehicleForm({
  initialVehicle = null,
  initialRegistrationNumber = '',
  title = null,
  submitLabel = null,
  onSubmit,
  onRegisterAndCheckIn = null,
  onCancel,
  submitting = false,
}) {
  const isEditing = Boolean(initialVehicle);
  const [form, setForm] = useState(EMPTY_FORM);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (initialVehicle) {
      setForm({
        registration_number: initialVehicle.registration_number || '',
        vehicle_type: initialVehicle.vehicle_type || 'car',
        owner_name: initialVehicle.owner_name || '',
        owner_phone: initialVehicle.owner_phone || '',
        owner_email: initialVehicle.owner_email || '',
      });
    } else {
      setForm({
        ...EMPTY_FORM,
        registration_number: initialRegistrationNumber || '',
      });
    }
    setErrors({});
  }, [initialVehicle, initialRegistrationNumber]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: '' }));
    }
  };

  const buildValidatedPayload = () => {
    const validationErrors = validateVehicleForm(form);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return null;
    }

    return isEditing
      ? {
          owner_name: form.owner_name.trim(),
          owner_phone: form.owner_phone.trim(),
          owner_email: form.owner_email.trim() || null,
        }
      : {
          registration_number: form.registration_number.trim().toUpperCase(),
          vehicle_type: form.vehicle_type,
          owner_name: form.owner_name.trim(),
          owner_phone: form.owner_phone.trim(),
          owner_email: form.owner_email.trim() || null,
        };
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const payload = buildValidatedPayload();
    if (!payload) return;

    // Handlers return false when saving failed; keep the operator's input then.
    const succeeded = await onSubmit(payload);
    if (!isEditing && succeeded !== false) {
      setForm(EMPTY_FORM);
    }
  };

  const handleRegisterAndCheckIn = async () => {
    if (!onRegisterAndCheckIn) return;
    const payload = buildValidatedPayload();
    if (!payload) return;

    const succeeded = await onRegisterAndCheckIn(payload);
    if (succeeded !== false) {
      setForm(EMPTY_FORM);
    }
  };

  return (
    <form className="card form-grid" onSubmit={handleSubmit} noValidate>
      <div className="card-header">
        <h3>
          {title || (isEditing ? 'Edit Vehicle Owner Details' : 'Register New Vehicle')}
        </h3>
      </div>

      <div className="form-row">
        <div className="form-group">
          <label htmlFor="registration_number">Registration Number *</label>
          <input
            id="registration_number"
            name="registration_number"
            type="text"
            value={form.registration_number}
            onChange={handleChange}
            disabled={isEditing || submitting}
            placeholder="e.g. KA01AB1234"
          />
          {errors.registration_number && (
            <span className="field-error">{errors.registration_number}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="vehicle_type">Vehicle Type *</label>
          <select
            id="vehicle_type"
            name="vehicle_type"
            value={form.vehicle_type}
            onChange={handleChange}
            disabled={isEditing || submitting}
          >
            <option value="car">Car (Floor 1 • ₹50/hr)</option>
            <option value="bike">Bike (Floor 2 • ₹30/hr)</option>
          </select>
          {errors.vehicle_type && (
            <span className="field-error">{errors.vehicle_type}</span>
          )}
        </div>
      </div>

      <div className="form-row">
        <div className="form-group">
          <label htmlFor="owner_name">Owner Name *</label>
          <input
            id="owner_name"
            name="owner_name"
            type="text"
            value={form.owner_name}
            onChange={handleChange}
            disabled={submitting}
            placeholder="Full name"
          />
          {errors.owner_name && (
            <span className="field-error">{errors.owner_name}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="owner_phone">Owner Phone *</label>
          <input
            id="owner_phone"
            name="owner_phone"
            type="text"
            value={form.owner_phone}
            onChange={handleChange}
            disabled={submitting}
            placeholder="e.g. 9876543210"
          />
          {errors.owner_phone && (
            <span className="field-error">{errors.owner_phone}</span>
          )}
        </div>

        <div className="form-group">
          <label htmlFor="owner_email">Owner Email (Optional)</label>
          <input
            id="owner_email"
            name="owner_email"
            type="email"
            value={form.owner_email}
            onChange={handleChange}
            disabled={submitting}
            placeholder="owner@example.com"
          />
          {errors.owner_email && (
            <span className="field-error">{errors.owner_email}</span>
          )}
        </div>
      </div>

      <div className="form-actions">
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting
            ? 'Saving...'
            : submitLabel || (isEditing ? 'Update Vehicle' : 'Register Vehicle')}
        </button>

        {!isEditing && onRegisterAndCheckIn && (
          <button
            type="button"
            className="btn btn-secondary"
            disabled={submitting}
            onClick={handleRegisterAndCheckIn}
          >
            Register & Check In
          </button>
        )}

        {onCancel && (isEditing || initialRegistrationNumber) && (
          <button
            type="button"
            className="btn btn-secondary"
            onClick={onCancel}
            disabled={submitting}
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
