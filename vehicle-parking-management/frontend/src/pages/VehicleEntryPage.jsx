import React, { useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import ErrorAlert from '../components/common/ErrorAlert';
import EntryForm from '../components/parking/EntryForm';
import TicketDisplay from '../components/parking/TicketDisplay';
import { recordPagePerformance } from '../observability/tracing';
import { recordVehicleEntry } from '../services/parkingService';

export default function VehicleEntryPage() {
  const [entryResult, setEntryResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    recordPagePerformance('VehicleEntryPage');
  }, []);

  const handleEntry = async (registrationNumber) => {
    setSubmitting(true);
    setError('');
    try {
      const result = await recordVehicleEntry(registrationNumber);
      setEntryResult(result);
      toast.success(
        `Allocated slot ${result.session.slot_number} for ${result.session.registration_number}`
      );
    } catch (err) {
      setError(err?.message || 'Failed to record vehicle entry.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Vehicle Entry</h1>
          <p className="page-subtitle">
            Check in a registered vehicle and generate its QR parking ticket
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="two-col-layout">
        <EntryForm onSubmit={handleEntry} submitting={submitting} />
        {entryResult && <TicketDisplay ticket={entryResult.ticket} />}
      </div>
    </div>
  );
}
