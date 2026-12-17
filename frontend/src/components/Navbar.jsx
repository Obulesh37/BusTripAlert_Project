import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, isAuthenticated, logout, getDashboardPathForRole } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [logoutError, setLogoutError] = useState('');

  const closeMenu = () => setMenuOpen(false);

  const handleLogout = async () => {
    setLogoutError('');
    try {
      await logout();
    } catch {
      setLogoutError(
        'Signed out on this device, but server token revocation could not be confirmed. Reconnect and try again.'
      );
    } finally {
      closeMenu();
      navigate('/login');
    }
  };

  return (
    <nav className="navbar navbar-expand-xl navbar-dark bta-navbar sticky-top">
      <div className="container">
        <Link className="navbar-brand d-flex align-items-center gap-2" to="/" onClick={closeMenu}>
          <span className="bta-brand-badge">
            <i className="bi bi-bus-front-fill" aria-hidden="true" />
          </span>
          <span className="d-flex flex-column lh-sm">
            <span className="fw-bold fs-5">BusTripAlert</span>
            <span className="small text-white-50 bta-brand-tagline">
              Journey information, clearly
            </span>
          </span>
        </Link>

        <button
          className="navbar-toggler"
          type="button"
          aria-controls="bta-primary-navigation"
          aria-expanded={menuOpen}
          aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setMenuOpen((open) => !open)}
        >
          <span className="navbar-toggler-icon" />
        </button>

        <div
          className={`collapse navbar-collapse ${menuOpen ? 'show' : ''}`}
          id="bta-primary-navigation"
        >
          <div className="navbar-nav ms-auto align-items-lg-center">
            <Link className="nav-link" to="/journeys" onClick={closeMenu}>Find buses</Link>
            <Link className="nav-link" to="/geography" onClick={closeMenu}>Geography</Link>
            <Link className="nav-link" to="/routes" onClick={closeMenu}>Routes</Link>
            {isAuthenticated && user ? (
              <>
                <Link
                  className="nav-link"
                  to={getDashboardPathForRole(user.role)}
                  onClick={closeMenu}
                >
                  Dashboard
                </Link>
                {(user.role === 'OPERATOR' || user.role === 'ADMIN') && (
                  <Link className="nav-link" to="/fleet-routes" onClick={closeMenu}>
                    Fleet & routes
                  </Link>
                )}
                {user.role === 'OPERATOR' && (
                  <Link className="nav-link" to="/dashboard/operator/journeys" onClick={closeMenu}>
                    Journeys
                  </Link>
                )}
                {user.role === 'ADMIN' && (
                  <Link className="nav-link" to="/admin/geography" onClick={closeMenu}>
                    Manage geography
                  </Link>
                )}
                <Link className="nav-link" to="/profile" onClick={closeMenu}>Profile</Link>
                <span className="bta-nav-user" title={user.email}>
                  {user.name || user.email} <span>{user.role}</span>
                </span>
                <button
                  type="button"
                  className="btn btn-sm btn-bta-accent ms-lg-2"
                  onClick={handleLogout}
                >
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link className="nav-link" to="/login" onClick={closeMenu}>Sign in</Link>
                <Link className="btn btn-sm btn-bta-accent ms-lg-2" to="/register" onClick={closeMenu}>
                  Create account
                </Link>
                <Link className="nav-link" to="/demo-login" onClick={closeMenu}>Internal demo</Link>
              </>
            )}
          </div>
        </div>
      </div>
      {logoutError && (
        <div className="container pb-2">
          <div className="small text-warning" role="alert">{logoutError}</div>
        </div>
      )}
    </nav>
  );
}
