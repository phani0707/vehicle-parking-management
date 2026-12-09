import React from 'react';
import { FiLogOut, FiMenu, FiShield, FiUser } from 'react-icons/fi';
import { useAuth } from '../../hooks/useAuth';

export default function Navbar({ onToggleSidebar }) {
  const { user, logout } = useAuth();

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button
          type="button"
          className="icon-btn mobile-only"
          onClick={onToggleSidebar}
          aria-label="Toggle navigation menu"
        >
          <FiMenu />
        </button>
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">
            P
          </span>
          <div>
            <span className="navbar-brand">ParkOps</span>
            <span className="navbar-tagline">Vehicle Parking Management</span>
          </div>
        </div>
      </div>

      <div className="navbar-right">
        {user && (
          <div className="user-badge">
            <span className="user-avatar" aria-hidden="true">
              <FiUser />
            </span>
            <span className="user-name">{user.username}</span>
            <span className="role-pill">
              <FiShield aria-hidden="true" /> {user.role}
            </span>
          </div>
        )}
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={logout}
        >
          <FiLogOut /> Logout
        </button>
      </div>
    </header>
  );
}
