import React, { useCallback, useEffect, useState } from 'react';
import { extractApiErrorMessage, operatorApi } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function OperatorDashboard() {
  const { user, refreshProfile } = useAuth();
  const [profile, setProfile] = useState(user?.operator_profile || null);
  const [workspaceStatus, setWorkspaceStatus] = useState({
    checked: false,
    allowed: false,
    message: '',
  });
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [contactPhone, setContactPhone] = useState('');
  const [address, setAddress] = useState('');
  const [saveMsg, setSaveMsg] = useState('');
  const [saveErr, setSaveErr] = useState('');
  const [saving, setSaving] = useState(false);

  const loadOperatorState = useCallback(async () => {
    setLoading(true);
    setProfileError('');
    try {
      const profRes = await operatorApi.getMyProfile();
      const loaded = profRes.data?.data?.operator_profile || null;
      setProfile(loaded);
      if (loaded) {
        setCompanyName(loaded.company_name || '');
        setContactPhone(loaded.contact_phone || '');
        setAddress(loaded.headquarters_address || '');
      }
    } catch (err) {
      setProfile(null);
      setProfileError(
        extractApiErrorMessage(err, 'Could not load your operator profile.')
      );
    }

    try {
      const wsRes = await operatorApi.checkWorkspace();
      setWorkspaceStatus({
        checked: true,
        allowed: true,
        message: wsRes.data?.message || 'Approved operator workspace active.',
      });
    } catch (err) {
      setWorkspaceStatus({
        checked: true,
        allowed: false,
        message: extractApiErrorMessage(err, 'Pending administrator approval.'),
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOperatorState();
  }, [loadOperatorState]);

  const handleUpdate = async (e) => {
    e.preventDefault();
    setSaveMsg('');
    setSaveErr('');
    setSaving(true);
    try {
      const res = await operatorApi.updateMyProfile({
        company_name: companyName,
        contact_phone: contactPhone,
        headquarters_address: address,
      });
      setProfile(res.data?.data?.operator_profile);
      await refreshProfile();
      setSaveMsg('Operator profile updated.');
    } catch (err) {
      setSaveErr(extractApiErrorMessage(err, 'Could not update operator profile.'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4 d-flex flex-wrap justify-content-between align-items-center gap-3">
        <div>
          <span className="badge bg-warning text-dark mb-2">Operator Portal</span>
          <h1 className="h3 fw-bold mb-1">
            Welcome, {profile?.company_name || user?.name || user?.email}
          </h1>
          <p className="mb-0 text-white-50">
            Manage your company profile and check approval before using operational tools.
          </p>
        </div>
        <div>
          {profile && (
            <span
              className={`badge rounded-pill px-3 py-2 ${
                profile.approval_status === 'APPROVED'
                  ? 'bg-success'
                  : profile.approval_status === 'PENDING'
                    ? 'bg-warning text-dark'
                    : 'bg-danger'
              }`}
            >
              {profile.approval_status_display || profile.approval_status}
            </span>
          )}
        </div>
      </div>

      {loading && (
        <div className="alert alert-info" role="status">
          Loading operator profile and workspace status...
        </div>
      )}
      {!loading && profileError && (
        <div className="alert alert-danger d-flex flex-wrap justify-content-between align-items-center gap-2" role="alert">
          <span>{profileError}</span>
          <button type="button" className="btn btn-sm btn-outline-danger" onClick={loadOperatorState}>
            Retry
          </button>
        </div>
      )}
      {workspaceStatus.checked && (
        <div
          className={`alert ${
            workspaceStatus.allowed ? 'alert-success' : 'alert-warning'
          } mb-4`}
          role="status"
        >
          <strong>Workspace status:</strong> {workspaceStatus.message}
        </div>
      )}

      {!loading && profile && (
        <div className="bta-card p-4">
          <h2 className="h5 fw-bold mb-1">Company profile</h2>
          <p className="small bta-muted-copy mb-4">
            Keep the contact details for your operator account up to date.
          </p>
          {saveMsg && <div className="alert alert-success small" role="status">{saveMsg}</div>}
          {saveErr && <div className="alert alert-danger small" role="alert">{saveErr}</div>}

          <form onSubmit={handleUpdate}>
            <div className="row g-3 mb-3">
              <div className="col-md-4">
                <label className="form-label" htmlFor="operator-company">Company name</label>
                <input
                  id="operator-company"
                  type="text"
                  className="form-control"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  maxLength="150"
                  required
                />
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="operator-phone">Support phone</label>
                <input
                  id="operator-phone"
                  type="text"
                  className="form-control"
                  value={contactPhone}
                  onChange={(e) => setContactPhone(e.target.value)}
                  autoComplete="tel"
                />
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="operator-address">Headquarters address</label>
                <input
                  id="operator-address"
                  type="text"
                  className="form-control"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  autoComplete="street-address"
                />
              </div>
            </div>
            <button type="submit" className="btn btn-bta-primary" disabled={saving} aria-busy={saving}>
              {saving ? 'Saving…' : 'Save company profile'}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
