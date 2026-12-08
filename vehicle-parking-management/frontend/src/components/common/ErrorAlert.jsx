import React from 'react';
import { FiAlertCircle, FiX } from 'react-icons/fi';

export default function ErrorAlert({ message, onDismiss }) {
  if (!message) return null;

  return (
    <div className="alert alert-error" role="alert">
      <div className="alert-content">
        <FiAlertCircle className="alert-icon" aria-hidden="true" />
        <span>{message}</span>
      </div>
      {onDismiss && (
        <button
          type="button"
          className="alert-close"
          onClick={onDismiss}
          aria-label="Dismiss error"
        >
          <FiX />
        </button>
      )}
    </div>
  );
}
