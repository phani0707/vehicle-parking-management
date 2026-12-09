import React, { useEffect, useState } from 'react';
import { FiLock, FiShield, FiUser } from 'react-icons/fi';
import { useNavigate } from 'react-router-dom';
import ErrorAlert from '../components/common/ErrorAlert';
import { useAuth } from '../hooks/useAuth';
import { recordPagePerformance } from '../observability/tracing';
import { validateLoginForm } from '../utils/validators';

export default function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({ username: '', password: '' });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    recordPagePerformance('LoginPage');
    if (isAuthenticated) {
      navigate('/', { replace: true });
    }
  }, [isAuthenticated, navigate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const validationErrors = validateLoginForm(form);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setSubmitting(true);
    setApiError('');
    try {
      await login(form.username.trim(), form.password);
      navigate('/', { replace: true });
    } catch (err) {
      setApiError(err?.message || 'Login failed. Please verify your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-wrapper">
      <div className="login-container">
        <div className="login-hero">
          <span className="brand-mark brand-mark-lg" aria-hidden="true">
            P
          </span>
          <h1>ParkOps Control Center</h1>
          <p>
            Real-time multi-floor parking operations, automated slot allocation,
            QR ticketing, and INR billing.
          </p>
          <div className="login-feature-pills">
            <span>Floor 1 • 100 Cars (₹50/hr)</span>
            <span>Floor 2 • 500 Bikes (₹30/hr)</span>
          </div>
        </div>

        <form className="card login-card" onSubmit={handleSubmit} noValidate>
          <div className="login-header">
            <div className="login-badge">
              <FiShield aria-hidden="true" /> Admin Console
            </div>
            <h2>Welcome back</h2>
            <p>Sign in with your administrator credentials to continue.</p>
          </div>

          <ErrorAlert message={apiError} onDismiss={() => setApiError('')} />

          <div className="form-group">
            <label htmlFor="username">Username</label>
            <div className="input-with-icon">
              <FiUser className="input-icon" aria-hidden="true" />
              <input
                id="username"
                name="username"
                type="text"
                autoComplete="username"
                value={form.username}
                onChange={(e) => {
                  setForm((prev) => ({ ...prev, username: e.target.value }));
                  if (errors.username) setErrors((prev) => ({ ...prev, username: '' }));
                }}
                placeholder="admin"
                disabled={submitting}
              />
            </div>
            {errors.username && <span className="field-error">{errors.username}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <div className="input-with-icon">
              <FiLock className="input-icon" aria-hidden="true" />
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={form.password}
                onChange={(e) => {
                  setForm((prev) => ({ ...prev, password: e.target.value }));
                  if (errors.password) setErrors((prev) => ({ ...prev, password: '' }));
                }}
                placeholder="••••••••"
                disabled={submitting}
              />
            </div>
            {errors.password && <span className="field-error">{errors.password}</span>}
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-full btn-lg"
            disabled={submitting}
          >
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}
