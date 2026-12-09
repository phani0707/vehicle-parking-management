import React, { useCallback, useEffect, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { FiCheckCircle, FiSmartphone } from 'react-icons/fi';
import { toast } from 'react-toastify';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ExitForm from '../components/parking/ExitForm';
import { recordPagePerformance } from '../observability/tracing';
import {
  confirmUpiPayment,
  getActiveSessions,
  getSession,
  recordVehicleExit,
} from '../services/parkingService';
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
  const [confirmingPayment, setConfirmingPayment] = useState(false);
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

  // Poll session status while UPI webhook confirmation is pending
  useEffect(() => {
    if (!exitReceipt || exitReceipt.payment_status !== 'pending') {
      return undefined;
    }

    const intervalId = setInterval(async () => {
      try {
        const updated = await getSession(exitReceipt.session_id);
        if (updated.payment_status && updated.payment_status !== 'pending') {
          setExitReceipt((prev) =>
            prev ? { ...prev, payment_status: updated.payment_status } : prev
          );
          if (updated.payment_status === 'paid') {
            toast.success('UPI payment settled via gateway webhook!');
          }
        }
      } catch {
        // Ignore transient polling errors; operator can still confirm manually.
      }
    }, 3000);

    return () => clearInterval(intervalId);
  }, [exitReceipt]);

  const handleExit = async (sessionId) => {
    setProcessingId(sessionId);
    setError('');
    try {
      const receipt = await recordVehicleExit(sessionId);
      setExitReceipt(receipt);
      toast.info(
        `Exit recorded for ${receipt.registration_number} — Scan UPI QR to pay ${formatCurrency(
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

  const handleConfirmPayment = async () => {
    if (!exitReceipt) return;
    setConfirmingPayment(true);
    setError('');
    try {
      const settled = await confirmUpiPayment(exitReceipt.session_id);
      setExitReceipt((prev) =>
        prev ? { ...prev, payment_status: settled.payment_status } : prev
      );
      toast.success('UPI payment confirmed!');
    } catch (err) {
      setError(err?.message || 'Failed to confirm UPI payment.');
    } finally {
      setConfirmingPayment(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Vehicle Exit & UPI Fee Collection</h1>
          <p className="page-subtitle">
            Rates: ₹50/hr (Car) • ₹30/hr (Bike) • Dynamic UPI QR & Webhook Settlement
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      {exitReceipt && (
        <div className="card receipt-card" data-testid="exit-receipt">
          <div className="card-header row-between">
            <div>
              <h3>Exit Receipt — {exitReceipt.registration_number}</h3>
              {exitReceipt.payment_reference && (
                <p className="card-subtitle mono-cell">
                  Ref: {exitReceipt.payment_reference}
                </p>
              )}
            </div>
            <span
              className={`badge ${
                exitReceipt.payment_status === 'paid'
                  ? 'badge-completed'
                  : exitReceipt.payment_status === 'failed'
                  ? 'badge-failed'
                  : 'badge-active'
              }`}
            >
              {exitReceipt.payment_status.toUpperCase()}
            </span>
          </div>

          <div className="exit-receipt-layout">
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
            </dl>

            {(exitReceipt.upi_qr_data || exitReceipt.upi_uri) && (
              <div className="upi-payment-box" data-testid="upi-payment-qr">
                <div className="upi-box-header">
                  <FiSmartphone aria-hidden="true" />
                  <span>Scan & Pay via UPI</span>
                </div>
                {exitReceipt.upi_qr_data ? (
                  <img
                    src={`data:image/png;base64,${exitReceipt.upi_qr_data}`}
                    alt={`UPI Payment QR for ${exitReceipt.payment_reference}`}
                    className="ticket-qr-img"
                  />
                ) : (
                  <QRCodeSVG value={exitReceipt.upi_uri} size={156} />
                )}
                <p className="upi-apps-hint">GPay • PhonePe • Paytm • BHIM</p>

                {exitReceipt.payment_status !== 'paid' && (
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={confirmingPayment}
                    onClick={handleConfirmPayment}
                  >
                    <FiCheckCircle />
                    {confirmingPayment ? 'Confirming...' : 'Confirm UPI Payment'}
                  </button>
                )}
              </div>
            )}
          </div>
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
