import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  FiBarChart2,
  FiClock,
  FiGrid,
  FiHome,
  FiLogIn,
  FiLogOut,
  FiTruck,
} from 'react-icons/fi';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: FiHome },
  { to: '/vehicles', label: 'Vehicles', icon: FiTruck },
  { to: '/slots', label: 'Parking Slots', icon: FiGrid },
  { to: '/entry', label: 'Vehicle Entry', icon: FiLogIn },
  { to: '/exit', label: 'Vehicle Exit', icon: FiLogOut },
  { to: '/history', label: 'Parking History', icon: FiClock },
  { to: '/reports', label: 'Reports', icon: FiBarChart2 },
];

export default function Sidebar({ open, onClose }) {
  return (
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="sidebar-header">
        <span className="sidebar-title">Operations</span>
        <span className="sidebar-subtitle">Multi-Floor Facility</span>
      </div>

      <nav className="sidebar-nav" aria-label="Main navigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? 'sidebar-link-active' : ''}`
            }
            onClick={onClose}
          >
            <Icon className="sidebar-icon" aria-hidden="true" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span className="sidebar-footer-title">Tariff & Capacity</span>
        <div className="tariff-row">
          <span>Floor 1 • Cars (100)</span>
          <strong>₹50/hr</strong>
        </div>
        <div className="tariff-row">
          <span>Floor 2 • Bikes (500)</span>
          <strong>₹30/hr</strong>
        </div>
      </div>
    </aside>
  );
}
