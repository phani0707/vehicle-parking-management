import React, { useCallback, useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ExitForm from '../components/parking/ExitForm';
import { recordPagePerformance } from '../observability/tracing';
import { getActiveSessions, recordVehicleExit } from '../services/parkingService';
import {
  formatCurrency,
  formatDateTime,
  formatDurationHours,
} from '../utils/formatters';

export default function VehicleExitPage() {
  const [activeSessions, setActiveSessions] = useState([]);
  const [exitReceipt, setExitReceipt] = useState(null);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState(null);
  const [error, setError] = useState('');

  const loadActive = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await getActiveSessions();
      setActiveSessions(data);
    } catch (err) {
      setError(err?.message || 'Failed to load active parking sessions.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    recordPagePerformance('VehicleExitPage');
    loadActive();
  }, [loadActive]);

  const handleExit = async (sessionId) => {
    setProcessingId(sessionId);
    setError('');
    try {
      const receipt = await recordVehicleExit(sessionId);
      setExitReceipt(receipt);
      toast.success(
        `Exit processed for ${receipt.registration_number} — Fee: ${formatCurrency(
          receipt.fee_amount,
          receipt.fee_currency
        )}`
      );
      await loadActive();
    } catch (err) {
      setError(err?.message || 'Failed to process vehicle exit.');
    } finally {
      setProcessingId(null);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Vehicle Exit & Fee Calculation</h1>
          <p className="page-subtitle">
            Rates: ₹50/hr (Car) • ₹30/hr (Bike) • Minimum 1 hour, rounded up
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {exitReceipt && (
        <div className="card receipt-card" data-testid="exit-receipt">
          <div className="card-header">
            <h3>Exit Receipt — {exitReceipt.registration_number}</h3>
          </div>
          <dl className="ticket-details">
            <div>
              <dt>Slot Released</dt>
              <dd className="mono-cell">{exitReceipt.slot_number}</dd>
            </div>
            <div>
              <dt>Entry Time</dt>
              <dd>{formatDateTime(exitReceipt.entry_time)}</dd>
            </div>
            <div>
              <dt>Exit Time</dt>
              <dd>{formatDateTime(exitReceipt.exit_time)}</dd>
            </div>
            <div>
              <dt>Duration</dt>
              <dd>{formatDurationHours(exitReceipt.duration_hours)}</dd>
            </div>
            <div>
              <dt>Total Fee</dt>
              <dd className="fee-highlight">
                {formatCurrency(exitReceipt.fee_amount, exitReceipt.fee_currency)}
              </dd>
            </div>
            <div>
              <dt>Payment Status</dt>
              <dd>
                <span className="badge badge-completed">
                  {exitReceipt.payment_status.toUpperCase()}
                </span>
              </dd>
            </div>
          </dl>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading parked vehicles..." />
      ) : (
        <ExitForm
          activeSessions={activeSessions}
          onProcessExit={handleExit}
          processingId={processingId}
        />
      )}
    </div>
  );
}
