import React from 'react';

export default function StatsCard({ title, value, subtitle, accent = 'blue' }) {
  return (
    <div className={`stats-card stats-card-${accent}`}>
      <span className="stats-card-title">{title}</span>
      <strong className="stats-card-value">{value}</strong>
      {subtitle && <span className="stats-card-subtitle">{subtitle}</span>}
    </div>
  );
}
