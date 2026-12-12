import React, { useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import ErrorAlert from '../components/common/ErrorAlert';
import EntryForm from '../components/parking/EntryForm';
import TicketDisplay from '../components/parking/TicketDisplay';
import VehicleForm from '../components/vehicles/VehicleForm';
import { recordPagePerformance } from '../observability/tracing';
import { recordVehicleEntry } from '../services/parkingService';
import { registerAndCheckIn } from '../utils/registerAndCheckIn';

export default function VehicleEntryPage() {
  const [entryResult, setEntryResult] = useState(null);
  const [pendingRegNumber, setPendingRegNumber] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    recordPagePerformance('VehicleEntryPage');
  }, []);

  const handleEntry = async (registrationNumber) => {
    setSubmitting(true);
    setError('');
    setPendingRegNumber('');
    try {
      const result = await recordVehicleEntry(registrationNumber);
      setEntryResult(result);
      toast.success(
        `Allocated slot ${result.session.slot_number} for ${result.session.registration_number}`
      );
    } catch (err) {
      if (err?.status === 404 || err?.errorCode === 'NOT_FOUND') {
        setPendingRegNumber(registrationNumber);
        toast.info(
          `${registrationNumber} is not registered yet — complete details below to register & check in.`
        );
      } else {
        setError(err?.message || 'Failed to record vehicle entry.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleInlineRegisterAndCheckIn = async (payload) => {
    setSubmitting(true);
    setError('');
    try {
      const result = await registerAndCheckIn(payload);
      setEntryResult(result);
      setPendingRegNumber('');
      toast.success(
        `Registered & allocated slot ${result.session.slot_number} for ${result.session.registration_number}`
      );
      return true;
    } catch (err) {
      setError(err?.message || 'Failed to register and check in vehicle.');
      return false;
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
            Enter a plate number — new vehicles can be registered and checked in seamlessly in one step
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="two-col-layout">
        <EntryForm onSubmit={handleEntry} submitting={submitting} />
        {entryResult && <TicketDisplay ticket={entryResult.ticket} />}
      </div>

      {pendingRegNumber && (
        <div className="inline-register-box" data-testid="inline-register-section">
          <div className="alert alert-info">
            <span>
              <strong>{pendingRegNumber}</strong> is not registered yet. Enter owner details below to register and check in immediately.
            </span>
          </div>
          <VehicleForm
            initialRegistrationNumber={pendingRegNumber}
            title={`Register & Check In — ${pendingRegNumber}`}
            submitLabel="Register & Check In"
            onSubmit={handleInlineRegisterAndCheckIn}
            onCancel={() => setPendingRegNumber('')}
            submitting={submitting}
          />
        </div>
      )}
    </div>
  );
}
