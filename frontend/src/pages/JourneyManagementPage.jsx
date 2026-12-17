import React, { useEffect, useMemo, useState } from 'react';
import {
  extractApiErrorMessage,
  fleetApi,
  journeyApi,
  routeApi,
} from '../api/client';

const emptyForm = {
  bus: '',
  route: '',
  boarding_stop: '',
  destination_stop: '',
  departure_at: '',
  arrival_at: '',
  fare: '',
  status: 'SCHEDULED',
};

function toLocalDateTime(value) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}

export default function JourneyManagementPage() {
  const [journeys, setJourneys] = useState([]);
  const [journeyPagination, setJourneyPagination] = useState(null);
  const [buses, setBuses] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [stops, setStops] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [editingOriginal, setEditingOriginal] = useState(null);
  const [editingStatus, setEditingStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingStops, setLoadingStops] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const eligibleRoutes = useMemo(
    () => routes.filter((route) =>
      route.is_active &&
      route.approval_status === 'APPROVED' &&
      route.eligibility?.eligible
    ),
    [routes]
  );

  const load = async (page = 1) => {
    setLoading(true);
    setError('');
    try {
      const [journeyRes, busRes, routeRes] = await Promise.all([
        journeyApi.list(page),
        fleetApi.list(),
        routeApi.list(1, 100),
      ]);
      setJourneys(journeyRes.data?.data?.schedules || []);
      setJourneyPagination(journeyRes.data?.data?.pagination || null);
      setBuses((busRes.data?.data?.buses || []).filter(
        (bus) => bus.is_active && bus.status === 'ACTIVE'
      ));
      setRoutes(routeRes.data?.data?.routes || []);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load journey data.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    let active = true;
    const routeId = form.route;
    if (!routeId) {
      setStops([]);
      setLoadingStops(false);
      return () => {
        active = false;
      };
    }
    setStops([]);
    setLoadingStops(true);
    routeApi.stops(routeId)
      .then((res) => {
        if (active) setStops(res.data?.data?.stops || []);
      })
      .catch((err) => {
        if (!active) return;
        setStops([]);
        setError(extractApiErrorMessage(err, 'Could not load route stops.'));
      })
      .finally(() => {
        if (active) setLoadingStops(false);
      });
    return () => {
      active = false;
    };
  }, [form.route]);

  const updateForm = (field, value) => {
    setMessage('');
    setError('');
    setForm((current) => ({
      ...current,
      [field]: value,
      ...(field === 'route' ? { boarding_stop: '', destination_stop: '' } : {}),
      ...(field === 'boarding_stop' ? { destination_stop: '' } : {}),
    }));
  };

  const boarding = stops.find((stop) => String(stop.id) === String(form.boarding_stop));
  const destinationOptions = boarding
    ? stops.filter((stop) => stop.sequence > boarding.sequence)
    : [];
  const statusOptions = editingStatus === 'SCHEDULED'
    ? [
      'SCHEDULED',
      ...(form.departure_at && form.arrival_at &&
        new Date(form.departure_at).getTime() <= Date.now() &&
        Date.now() < new Date(form.arrival_at).getTime()
        ? ['IN_PROGRESS']
        : []),
      'CANCELLED',
    ]
    : editingStatus === 'IN_PROGRESS'
      ? [
        'IN_PROGRESS',
        ...(form.arrival_at && Date.now() >= new Date(form.arrival_at).getTime()
          ? ['COMPLETED']
          : []),
        'CANCELLED',
      ]
      : [editingStatus];

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setMessage('');
    setError('');
    if (loadingStops) {
      setError('Wait for route stops to finish loading before saving.');
      setSaving(false);
      return;
    }
    if (boarding && form.destination_stop) {
      const destination = stops.find((stop) => String(stop.id) === String(form.destination_stop));
      if (!destination || destination.sequence <= boarding.sequence) {
        setError('Destination stop must occur after the boarding stop in route order.');
        setSaving(false);
        return;
      }
    }
    if (editingId && form.status === 'CANCELLED' && editingStatus !== 'CANCELLED') {
      if (!window.confirm('Cancel this journey? It will no longer be available in customer search.')) {
        setSaving(false);
        return;
      }
    }
    try {
      const payload = {
        bus: Number(form.bus),
        route: Number(form.route),
        boarding_stop: Number(form.boarding_stop),
        destination_stop: Number(form.destination_stop),
        fare: form.fare,
        status: form.status,
      };
      if (!editingId || form.departure_at !== toLocalDateTime(editingOriginal.departure_at)) {
        payload.departure_at = new Date(form.departure_at).toISOString();
      }
      if (!editingId || form.arrival_at !== toLocalDateTime(editingOriginal.arrival_at)) {
        payload.arrival_at = new Date(form.arrival_at).toISOString();
      }
      if (editingId) {
        await journeyApi.update(editingId, payload);
        setMessage('Journey updated successfully.');
      } else {
        await journeyApi.create(payload);
        setMessage('Journey created successfully.');
      }
      setForm(emptyForm);
      setEditingId(null);
      setEditingOriginal(null);
      setEditingStatus(null);
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not save journey.'));
    } finally {
      setSaving(false);
    }
  };

  const editJourney = (journey) => {
    setEditingId(journey.id);
    setEditingOriginal(journey);
    setEditingStatus(journey.status);
    setForm({
      bus: String(journey.bus),
      route: String(journey.route),
      boarding_stop: String(journey.boarding_stop || ''),
      destination_stop: String(journey.destination_stop || ''),
      departure_at: toLocalDateTime(journey.departure_at),
      arrival_at: toLocalDateTime(journey.arrival_at),
      fare: journey.fare,
      status: journey.status,
    });
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditingOriginal(null);
    setEditingStatus(null);
    setForm(emptyForm);
  };

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Operator Operations</span>
        <h1 className="h3 fw-bold mb-1">Journey Management</h1>
        <p className="mb-0 text-white-50">Create and manage journeys on approved route sections.</p>
      </div>

      {message && <div className="alert alert-success" role="status">{message}</div>}
      {error && <div className="alert alert-danger" role="alert">{error}</div>}

      <div className="bta-card p-4 mb-4">
        <h2 className="h5 fw-bold">{editingId ? 'Edit Journey' : 'Create Journey'}</h2>
        {loading ? (
          <div className="text-secondary py-3" role="status">Loading operator resources…</div>
        ) : (
          <form onSubmit={handleSubmit} aria-busy={saving}>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="form-label" htmlFor="journey-bus">Bus</label>
                <select id="journey-bus" className="form-select" value={form.bus} onChange={(e) => updateForm('bus', e.target.value)} required>
                  <option value="">Select your bus</option>
                  {buses.map((bus) => <option key={bus.id} value={bus.id}>{bus.registration_number} - {bus.name}</option>)}
                </select>
                {!buses.length && <p className="small text-muted mt-2 mb-0">No active buses are available for scheduling.</p>}
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="journey-route">Approved route</label>
                <select id="journey-route" className="form-select" value={form.route} onChange={(e) => updateForm('route', e.target.value)} required>
                  <option value="">Select approved eligible route</option>
                  {eligibleRoutes.map((route) => <option key={route.id} value={route.id}>{route.name || `${route.origin} to ${route.destination}`}</option>)}
                </select>
                {!eligibleRoutes.length && <p className="small text-muted mt-2 mb-0">No approved, eligible routes are available yet.</p>}
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="journey-boarding-stop">Boarding stop</label>
                <select id="journey-boarding-stop" className="form-select" value={form.boarding_stop} onChange={(e) => updateForm('boarding_stop', e.target.value)} disabled={!form.route || loadingStops} required>
                  <option value="">{loadingStops ? 'Loading route stops...' : 'Select boarding stop'}</option>
                  {stops.map((stop) => <option key={stop.id} value={stop.id}>{stop.sequence}. {stop.name}</option>)}
                </select>
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="journey-destination-stop">Destination stop</label>
                <select id="journey-destination-stop" className="form-select" value={form.destination_stop} onChange={(e) => updateForm('destination_stop', e.target.value)} disabled={!boarding || loadingStops} required>
                  <option value="">Select destination stop</option>
                  {destinationOptions.map((stop) => <option key={stop.id} value={stop.id}>{stop.sequence}. {stop.name}</option>)}
                </select>
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="journey-departure">Departure date and time</label>
                <input id="journey-departure" type="datetime-local" className="form-control" value={form.departure_at} onChange={(e) => updateForm('departure_at', e.target.value)} required />
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="journey-arrival">Arrival date and time</label>
                <input id="journey-arrival" type="datetime-local" className="form-control" value={form.arrival_at} onChange={(e) => updateForm('arrival_at', e.target.value)} required />
              </div>
              <div className="col-md-2">
                <label className="form-label" htmlFor="journey-fare">Fare</label>
                <input id="journey-fare" type="number" min="0" step="0.01" className="form-control" value={form.fare} onChange={(e) => updateForm('fare', e.target.value)} required />
              </div>
              <div className="col-md-2">
                <label className="form-label" htmlFor="journey-status">Status</label>
                {editingId ? (
                  <select id="journey-status" className="form-select" value={form.status} onChange={(e) => updateForm('status', e.target.value)}>
                    {statusOptions.map((status) => (
                      <option key={status} value={status}>{status.replace('_', ' ')}</option>
                    ))}
                  </select>
                ) : (
                  <output className="form-control bg-light" id="journey-status">Scheduled</output>
                )}
              </div>
            </div>
            <div className="mt-3 d-flex gap-2">
              <button className="btn btn-bta-primary" type="submit" disabled={saving} aria-busy={saving}>{saving ? 'Saving…' : editingId ? 'Save changes' : 'Create journey'}</button>
              {editingId && <button className="btn btn-outline-secondary" type="button" onClick={cancelEdit}>Cancel</button>}
            </div>
          </form>
        )}
      </div>

      <div className="bta-card p-4">
        <h2 className="h5 fw-bold mb-3">Your Journeys</h2>
        {loading ? (
          <div className="text-secondary">Loading journeys...</div>
        ) : journeys.length === 0 ? (
          <div className="text-secondary">No journeys have been created yet.</div>
        ) : (
          <div className="table-responsive">
            <table className="table align-middle mb-0">
              <thead><tr><th>Route</th><th>Section</th><th>Bus</th><th>Schedule</th><th>Status</th><th></th></tr></thead>
              <tbody>
                {journeys.map((journey) => (
                  <tr key={journey.id}>
                    <td>{journey.route_name}</td>
                    <td>{journey.boarding_stop_name} <i className="bi bi-arrow-right"></i> {journey.destination_stop_name}</td>
                    <td>{journey.bus_name}</td>
                    <td>{new Date(journey.departure_at).toLocaleString()}<br/><small>{new Date(journey.arrival_at).toLocaleString()}</small></td>
                    <td><span className="badge text-bg-secondary">{journey.status}</span></td>
                    <td><button type="button" className="btn btn-sm btn-outline-primary" onClick={() => editJourney(journey)}>Edit</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      {journeyPagination?.total_pages > 1 && (
        <nav className="d-flex justify-content-center align-items-center gap-3 mt-4" aria-label="Operator journey pages">
          <button
            type="button"
            className="btn btn-sm btn-outline-secondary"
            disabled={journeyPagination.page <= 1 || loading}
            onClick={() => load(journeyPagination.page - 1)}
          >
            Previous
          </button>
          <span className="small text-muted">
            Page {journeyPagination.page} of {journeyPagination.total_pages}
          </span>
          <button
            type="button"
            className="btn btn-sm btn-outline-secondary"
            disabled={journeyPagination.page >= journeyPagination.total_pages || loading}
            onClick={() => load(journeyPagination.page + 1)}
          >
            Next
          </button>
        </nav>
      )}
    </div>
  );
}
