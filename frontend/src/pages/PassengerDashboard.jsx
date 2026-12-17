import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ApiConnectionPanel from '../components/ApiConnectionPanel';
import { useAuth } from '../context/AuthContext';
import { notificationApi } from '../api/client';

export default function PassengerDashboard() {
  const { user } = useAuth();
  const [alerts, setAlerts] = useState([]);
  const [alertsLoading, setAlertsLoading] = useState(true);
  const [alertError, setAlertError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadAlerts() {
      try {
        const response = await notificationApi.listAlerts();
        if (active) setAlerts(response.data?.data?.alerts || []);
      } catch {
        if (active) setAlertError('Could not load trip alerts.');
      } finally {
        if (active) setAlertsLoading(false);
      }
    }
    loadAlerts();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Passenger Portal</span>
        <h1 className="h3 fw-bold mb-1">Welcome, {user?.name || user?.email}</h1>
        <p className="mb-0 text-white-50">
          Your travel information and account tools, together in one place.
        </p>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-12 col-sm-6 col-xl-3">
          <div className="bta-card bta-feature-card">
            <span className="bta-feature-icon"><i className="bi bi-search" aria-hidden="true" /></span>
            <div className="small text-muted">Travel planning</div>
            <div className="h5 fw-bold">Find a journey</div>
            <Link to="/journeys" className="btn btn-bta-primary mt-1">
              Search Buses
            </Link>
          </div>
        </div>
        <div className="col-12 col-sm-6 col-xl-3">
          <div className="bta-card bta-feature-card">
            <span className="bta-feature-icon"><i className="bi bi-person-badge" aria-hidden="true" /></span>
            <div className="small text-muted">Role</div>
            <div className="h5 fw-bold">{user?.role}</div>
          </div>
        </div>
        <div className="col-12 col-sm-6 col-xl-3">
          <div className="bta-card bta-feature-card">
            <span className="bta-feature-icon"><i className="bi bi-envelope" aria-hidden="true" /></span>
            <div className="small text-muted">Email</div>
            <div className="fw-semibold text-break">{user?.email}</div>
          </div>
        </div>
        <div className="col-12 col-sm-6 col-xl-3">
          <div className="bta-card bta-feature-card">
            <span className="bta-feature-icon"><i className="bi bi-person-lines-fill" aria-hidden="true" /></span>
            <div className="small text-muted">Profile</div>
            <Link to="/profile" className="btn btn-bta-primary mt-1">
              Manage Profile
            </Link>
          </div>
        </div>
      </div>

      <div className="bta-card p-3 mb-4">
        <h2 className="h5 fw-bold mb-3">Active trip alerts</h2>
        {alertsLoading && <p className="text-muted mb-0" role="status">Loading trip alerts…</p>}
        {alertError && <div className="text-danger small" role="alert">{alertError}</div>}
        {alerts.map((alert) => (
          <div className="border-bottom py-2" key={alert.alert_id}>
            <span className="badge text-bg-warning me-2">{alert.alert_type}</span>
            <strong>{alert.route_name || 'Route alert'}</strong>
            {alert.stop_name && <> - {alert.stop_name}</>}
            <div>{alert.message}</div>
          </div>
        ))}
        {alerts.length === 0 && !alertsLoading && !alertError && (
          <p className="text-muted mb-0">No active trip alerts right now.</p>
        )}
      </div>

      <ApiConnectionPanel />
    </div>
  );
}
