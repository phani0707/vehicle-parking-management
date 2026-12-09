import React from 'react';

export default function StatsCard({
  title,
  value,
  subtitle,
  accent = 'blue',
  icon: Icon = null,
  progress = null,
}) {
  const clamped =
    typeof progress === 'number'
      ? Math.min(100, Math.max(0, Math.round(progress)))
      : null;

  return (
    <div className={`stats-card stats-card-${accent}`}>
      <div className="stats-card-top">
        <span className="stats-card-title">{title}</span>
        {Icon && (
          <span className={`stats-card-icon stats-icon-${accent}`} aria-hidden="true">
            <Icon />
          </span>
        )}
      </div>
      <strong className="stats-card-value">{value}</strong>
      {clamped !== null && (
        <div className="progress-track" aria-label={`${clamped}% occupied`}>
          <div
            className={`progress-fill progress-${accent}`}
            style={{ width: `${clamped}%` }}
          />
        </div>
      )}
      {subtitle && <span className="stats-card-subtitle">{subtitle}</span>}
    </div>
  );
}
