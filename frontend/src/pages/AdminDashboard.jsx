import React, { useCallback, useEffect, useState } from 'react';
import { authApi, extractApiErrorMessage, operatorApi } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function AdminDashboard() {
  const { user } = useAuth();
  const [users, setUsers] = useState([]);
  const [operators, setOperators] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionMsg, setActionMsg] = useState('');
  const [actionId, setActionId] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [usersRes, opsRes] = await Promise.all([
        authApi.getAdminUsers(),
        operatorApi.listProfiles(),
      ]);
      setUsers(usersRes.data?.data?.users || []);
      setOperators(opsRes.data?.data?.operators || []);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load admin dashboard data.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleApprove = async (id) => {
    setActionMsg('');
    setActionId(id);
    try {
      const res = await operatorApi.approve(id);
      setActionMsg(res.data?.message || 'Operator approved.');
      await loadData();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to approve operator.'));
    } finally {
      setActionId(null);
    }
  };

  const handleReject = async (id) => {
    const operator = operators.find((item) => item.id === id);
    if (!window.confirm(`Reject the application for ${operator?.company_name || 'this operator'}?`)) {
      return;
    }
    setActionMsg('');
    setActionId(id);
    try {
      const res = await operatorApi.reject(id, 'Rejected via Admin Dashboard');
      setActionMsg(res.data?.message || 'Operator rejected.');
      await loadData();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Failed to reject operator.'));
    } finally {
      setActionId(null);
    }
  };

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Platform Admin Control</span>
        <h1 className="h3 fw-bold mb-1">Welcome, {user?.name || user?.email}</h1>
        <p className="mb-0 text-white-50">
          Review operator applications and oversee platform accounts.
        </p>
      </div>

      {error && <div className="alert alert-danger small" role="alert">{error}</div>}
      {actionMsg && <div className="alert alert-success small" role="status">{actionMsg}</div>}

      <div className="bta-card p-4 mb-4">
        <h2 className="h5 fw-bold mb-1">Operator applications</h2>
        <p className="small bta-muted-copy mb-3">Review each application before enabling operational access.</p>
        <div className="table-responsive">
          <table className="table table-sm align-middle mb-0">
            <thead>
              <tr>
                <th>Company</th>
                <th>Owner Email</th>
                <th>License</th>
                <th>Status</th>
                <th className="text-end">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan="5" className="text-center text-muted py-3">Loading operator profiles...</td></tr>
              ) : error ? (
                <tr><td colSpan="5" className="text-center text-muted py-3">Operator profiles could not be loaded.</td></tr>
              ) : operators.map((op) => (
                <tr key={op.id}>
                  <td className="fw-semibold">{op.company_name}</td>
                  <td>{op.owner_email}</td>
                  <td>{op.license_number}</td>
                  <td>
                    <span
                      className={`badge ${
                        op.approval_status === 'APPROVED'
                          ? 'bg-success'
                          : op.approval_status === 'PENDING'
                            ? 'bg-warning text-dark'
                            : 'bg-danger'
                      }`}
                    >
                      {op.approval_status}
                    </span>
                  </td>
                  <td className="text-end">
                    <div className="btn-group btn-group-sm">
                      <button
                        type="button"
                        className="btn btn-outline-success"
                        onClick={() => handleApprove(op.id)}
                        disabled={op.approval_status === 'APPROVED' || actionId === op.id}
                        aria-busy={actionId === op.id}
                      >
                        {actionId === op.id ? 'Saving…' : 'Approve'}
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline-danger"
                        onClick={() => handleReject(op.id)}
                        disabled={op.approval_status === 'REJECTED' || actionId === op.id}
                      >
                        Reject
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!loading && !error && operators.length === 0 && (
                <tr>
                  <td colSpan="5" className="text-center text-muted py-3">
                    No operator profiles registered yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="bta-card p-4">
        <h2 className="h5 fw-bold mb-3">Platform accounts <span className="text-muted fw-normal">({users.length})</span></h2>
        <div className="table-responsive">
          <table className="table table-sm align-middle mb-0">
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Active</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan="4" className="text-center text-muted py-3">Loading user accounts...</td></tr>
              ) : error ? (
                <tr><td colSpan="4" className="text-center text-muted py-3">User accounts could not be loaded.</td></tr>
              ) : users.map((item) => (
                <tr key={item.id}>
                  <td>{item.name || '—'}</td>
                  <td>{item.email}</td>
                  <td>
                    <span className="badge text-bg-secondary">{item.role}</span>
                  </td>
                  <td>{item.is_active ? 'Yes' : 'No'}</td>
                </tr>
              ))}
              {!loading && !error && users.length === 0 && (
                <tr>
                  <td colSpan="4" className="text-center text-muted py-3">
                    No user accounts found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
