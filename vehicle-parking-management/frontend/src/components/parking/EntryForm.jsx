import React, { useState } from 'react';

export default function EntryForm({ onSubmit, submitting = false }) {
  const [registrationNumber, setRegistrationNumber] = useState('');
  const [validationError, setValidationError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    const cleaned = registrationNumber.trim().toUpperCase();
    if (!cleaned) {
      setValidationError('Please enter a registered vehicle number.');
      return;
    }
    setValidationError('');
    await onSubmit(cleaned);
    setRegistrationNumber('');
  };

  return (
    <form className="card form-grid" onSubmit={handleSubmit} noValidate>
      <div className="card-header">
        <h3>Check-In Registered Vehicle</h3>
        <p className="card-subtitle">
          Automatically allocates Floor 1 for cars or Floor 2 for bikes and issues a QR ticket.
        </p>
      </div>

      <div className="form-group">
        <label htmlFor="entry_registration">Vehicle Registration Number *</label>
        <input
          id="entry_registration"
          type="text"
          value={registrationNumber}
          onChange={(e) => {
            setRegistrationNumber(e.target.value);
            if (validationError) setValidationError('');
          }}
          placeholder="e.g. KA01AB1234"
          disabled={submitting}
        />
        {validationError && <span className="field-error">{validationError}</span>}
      </div>

      <div className="form-actions">
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? 'Allocating Slot...' : 'Check In & Generate Ticket'}
        </button>
      </div>
    </form>
  );
}
