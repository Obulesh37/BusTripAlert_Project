import React, { useEffect, useMemo, useState } from 'react';
import { geographyApi, routeApi } from '../api/client';
import { extractApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';

function RouteMapPreview({ mapData }) {
  const coordinates = mapData?.geometry?.coordinates || [];
  const stops = mapData?.verified_stops || [];
  const points = coordinates.length
    ? coordinates.map(([longitude, latitude]) => ({ longitude, latitude }))
    : stops.map((stop) => ({
      longitude: Number(stop.longitude),
      latitude: Number(stop.latitude),
    }));

  if (!points.length) {
    return <div className="alert alert-warning">No verified map coordinates are available for this route.</div>;
  }

  const longitudes = points.map((point) => point.longitude);
  const latitudes = points.map((point) => point.latitude);
  const minLongitude = Math.min(...longitudes);
  const maxLongitude = Math.max(...longitudes);
  const minLatitude = Math.min(...latitudes);
  const maxLatitude = Math.max(...latitudes);
  const x = (longitude) => 24 + ((longitude - minLongitude) / (maxLongitude - minLongitude || 1)) * 452;
  const y = (latitude) => 24 + ((maxLatitude - latitude) / (maxLatitude - minLatitude || 1)) * 252;
  const polyline = points.map((point) => `${x(point.longitude)},${y(point.latitude)}`).join(' ');

  return (
    <div>
      <svg
        viewBox="0 0 500 300"
        role="img"
        aria-label={coordinates.length ? 'Verified route geometry preview' : 'Verified stop coordinates preview'}
        className="w-100 border rounded bg-light"
        style={{ maxHeight: 340 }}
      >
        <polyline points={polyline} fill="none" stroke="#146c43" strokeWidth="4" />
        {points.map((point, index) => (
          <circle key={`${point.longitude}-${point.latitude}-${index}`} cx={x(point.longitude)} cy={y(point.latitude)} r="5" fill="#0d6efd">
            <title>{stops[index]?.name || `Verified route point ${index + 1}`}</title>
          </circle>
        ))}
      </svg>
      <div className="small text-muted mt-2">
        {coordinates.length
          ? `Verified ${mapData.geometry.type} route geometry`
          : 'Preview connects verified stop coordinates; it is not road geometry.'}
        {' '}Source: {mapData.geometry_source_name || 'Verified stop coordinates'}
        {mapData.geometry_provenance && (
          <> · <a href={mapData.geometry_provenance} target="_blank" rel="noreferrer">Source evidence</a></>
        )}
      </div>
    </div>
  );
}

export default function RouteMasterPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'ADMIN';
  const canEditStops = isAdmin || user?.role === 'OPERATOR';
  const [query, setQuery] = useState('');
  const [routes, setRoutes] = useState([]);
  const [routePagination, setRoutePagination] = useState(null);
  const [masterStops, setMasterStops] = useState([]);
  const [selected, setSelected] = useState(null);
  const [stops, setStops] = useState([]);
  const [mapData, setMapData] = useState(null);
  const [mapError, setMapError] = useState('');
  const [eligibility, setEligibility] = useState(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [stopForm, setStopForm] = useState({ geography_stop: '', sequence: '' });
  const [routeEvidence, setRouteEvidence] = useState('');
  const [routeEvidenceName, setRouteEvidenceName] = useState('');
  const [routeNotes, setRouteNotes] = useState('');
  const [geometryEvidence, setGeometryEvidence] = useState('');
  const [geometrySourceName, setGeometrySourceName] = useState('');
  const [geometryJson, setGeometryJson] = useState('');
  const [stopEvidence, setStopEvidence] = useState({});
  const [stopEvidenceNames, setStopEvidenceNames] = useState({});
  const [stopNotes, setStopNotes] = useState({});
  const [gpsEvidence, setGpsEvidence] = useState({});
  const [gpsSourceNames, setGpsSourceNames] = useState({});
  const [routeRejectionReason, setRouteRejectionReason] = useState('');
  const [routeForm, setRouteForm] = useState({
    name: '',
    origin_stop: '',
    destination_stop: '',
    distance_km: '',
    estimated_duration_minutes: '',
  });

  const loadRoutes = async (search = '', page = 1) => {
    setError('');
    setLoading(true);
    try {
      const response = search
        ? await routeApi.search(search, page)
        : await routeApi.list(page);
      setRoutes(response.data?.data?.routes || []);
      setRoutePagination(response.data?.data?.pagination || null);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load approved routes.'));
    } finally {
      setLoading(false);
    }
  };

  const loadMasterStops = async () => {
    try {
      const response = await geographyApi.stops();
      setMasterStops(response.data?.data?.stops || []);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load verified geography stops.'));
    }
  };

  useEffect(() => {
    loadRoutes();
    if (canEditStops) loadMasterStops();
  }, [canEditStops]);

  const openRoute = async (route) => {
    setSelected(route);
    setStops(route.stops || []);
    setMapData(null);
    setMapError('');
    setEligibility(route.eligibility || null);
    setError('');
    setMessage('');
    setRouteEvidence('');
    setRouteEvidenceName('');
    setRouteNotes('');
    setGeometryEvidence('');
    setGeometrySourceName('');
    setGeometryJson('');
    try {
      const [detailResponse, stopsResponse, eligibilityResponse] = await Promise.all([
        routeApi.detail(route.id),
        routeApi.stops(route.id),
        routeApi.eligibility(route.id),
      ]);
      const detail = detailResponse.data?.data?.route || route;
      const routeStops = stopsResponse.data?.data?.stops || [];
      setSelected(detail);
      setStops(routeStops);
      setEligibility(eligibilityResponse.data?.data?.eligibility || detail.eligibility || null);
      if (detail.approval_status === 'APPROVED' && detail.eligibility?.eligible) {
        try {
          const mapResponse = await routeApi.map(route.id);
          setMapData(mapResponse.data?.data || null);
        } catch (err) {
          setMapError(extractApiErrorMessage(err, 'Could not load the verified map preview.'));
        }
      }
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load route details.'));
    }
  };

  const addStop = async (event) => {
    event.preventDefault();
    if (!selected) return;
    setError('');
    setMessage('');
    try {
      await routeApi.createStop(selected.id, {
        geography_stop: Number(stopForm.geography_stop),
        sequence: Number(stopForm.sequence),
      });
      setStopForm({ geography_stop: '', sequence: '' });
      setMessage('Geography stop added to the route. An administrator must verify it.');
      await openRoute(selected);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not add this geography stop.'));
    }
  };

  const verifyRoute = async () => {
    if (!selected) return;
    setError('');
    setMessage('');
    try {
      const response = await routeApi.verify(selected.id, {
        provenance: routeEvidence,
        provenance_name: routeEvidenceName,
        verification_notes: routeNotes,
        ...(geometryJson.trim()
          ? {
            geometry: JSON.parse(geometryJson),
            geometry_provenance: geometryEvidence,
            geometry_source_name: geometrySourceName,
          }
          : {}),
      });
      setMessage(response.data?.message || 'Route verification recorded.');
      await openRoute(response.data?.data?.route || selected);
      await loadRoutes(query);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Route verification failed.'));
    }
  };

  const verifyStop = async (stop) => {
    setError('');
    setMessage('');
    try {
      const response = await routeApi.verifyStop(selected.id, stop.id, {
        provenance: stopEvidence[stop.id] || '',
        provenance_name: stopEvidenceNames[stop.id] || '',
        verification_notes: stopNotes[stop.id] || '',
        gps_provenance: gpsEvidence[stop.id] || '',
        gps_source_name: gpsSourceNames[stop.id] || '',
      });
      setMessage(response.data?.message || 'Stop verification recorded.');
      await openRoute(selected);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Stop verification failed.'));
    }
  };

  const approveRoute = async () => {
    if (!selected) return;
    setError('');
    setMessage('');
    try {
      const response = await routeApi.approve(selected.id);
      setMessage(response.data?.message || 'Route approved.');
      await loadRoutes(query);
      await openRoute(response.data?.data?.route || selected);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Route does not meet approval requirements.'));
    }
  };

  const submitRoute = async () => {
    if (!selected) return;
    setError('');
    setMessage('');
    try {
      const response = await routeApi.submit(selected.id);
      setMessage(response.data?.message || 'Route submitted.');
      await loadRoutes(query);
      await openRoute(response.data?.data?.route || selected);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Route could not be submitted.'));
    }
  };

  const rejectRoute = async () => {
    if (!selected) return;
    if (!routeRejectionReason.trim()) {
      setError('Provide a rejection reason.');
      return;
    }
    if (!window.confirm(`Reject route "${selected.name}"?`)) return;
    setError('');
    setMessage('');
    try {
      const response = await routeApi.reject(selected.id, routeRejectionReason);
      setMessage(response.data?.message || 'Route rejected.');
      await loadRoutes(query);
      await openRoute(response.data?.data?.route || selected);
      setRouteRejectionReason('');
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Route could not be rejected.'));
    }
  };

  const reorderStops = async (fromIndex, toIndex) => {
    const reordered = [...stops];
    const [item] = reordered.splice(fromIndex, 1);
    reordered.splice(toIndex, 0, item);
    try {
      await routeApi.reorderStops(selected.id, reordered.map((stop) => stop.id));
      await openRoute(selected);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not reorder route stops.'));
    }
  };

  const createRoute = async (event) => {
    event.preventDefault();
    setError('');
    setMessage('');
    if (!routeForm.origin_stop || !routeForm.destination_stop) {
      setError('Select verified geography bus stops for both route endpoints.');
      return;
    }
    if (routeForm.origin_stop === routeForm.destination_stop) {
      setError('Route origin and destination must be different bus stops.');
      return;
    }
    try {
      const response = await routeApi.create({
        name: routeForm.name.trim(),
        origin_stop: Number(routeForm.origin_stop),
        destination_stop: Number(routeForm.destination_stop),
        distance_km: routeForm.distance_km === '' ? null : Number(routeForm.distance_km),
        estimated_duration_minutes: routeForm.estimated_duration_minutes === ''
          ? null
          : Number(routeForm.estimated_duration_minutes),
      });
      const route = response.data?.data?.route;
      setRouteForm({
        name: '',
        origin_stop: '',
        destination_stop: '',
        distance_km: '',
        estimated_duration_minutes: '',
      });
      setMessage(response.data?.message || 'Route draft created.');
      await loadRoutes(query);
      if (route) await openRoute(route);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create the route draft.'));
    }
  };

  const removeStop = async (stop) => {
    if (!window.confirm(`Remove ${stop.name} from this route?`)) return;
    setError('');
    setMessage('');
    try {
      await routeApi.removeStop(selected.id, stop.id);
      setMessage('Route stop removed.');
      await openRoute(selected);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not remove this route stop.'));
    }
  };

  const routeListHeading = useMemo(
    () => isAdmin ? 'Route Candidates and Approved Routes' : 'Approved Routes',
    [isAdmin],
  );

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Route Master</span>
        <h1 className="h3 fw-bold mb-1">Routes, Stops & GPS Verification</h1>
        <p className="mb-0 text-white-50">Only eligible, approved routes are available to journeys.</p>
      </div>
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {message && <div className="alert alert-success" role="status">{message}</div>}

      <div className="bta-card p-4 mb-4">
        <div className="row g-3 align-items-end">
          <div className="col-md-8">
            <label className="form-label" htmlFor="route-master-search">Search routes</label>
            <input
              id="route-master-search"
              className="form-control"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search Vijayawada, Hyderabad, or route identifier"
            />
          </div>
          <div className="col-md-4 d-flex gap-2">
            <button type="button" className="btn btn-bta-primary flex-fill" onClick={() => loadRoutes(query)}>Search Database</button>
            {isAdmin && <button type="button" className="btn btn-outline-secondary" onClick={() => loadRoutes()}>All</button>}
          </div>
        </div>
      </div>

      {(isAdmin || user?.role === 'OPERATOR') && (
        <form className="bta-card p-4 mb-4" onSubmit={createRoute}>
          <h2 className="h5 fw-bold">Create Route Draft</h2>
          <div className="row g-3">
            <div className="col-md-2">
              <label className="form-label" htmlFor="route-draft-name">Route name</label>
              <input id="route-draft-name" className="form-control" value={routeForm.name} minLength="2" maxLength="150" required onChange={(event) => setRouteForm({ ...routeForm, name: event.target.value })} />
            </div>
            <div className="col-md-3">
              <label className="form-label" htmlFor="route-draft-origin">Origin bus stop</label>
              <select id="route-draft-origin" className="form-select" value={routeForm.origin_stop} required onChange={(event) => setRouteForm({ ...routeForm, origin_stop: event.target.value })}>
                <option value="">Select verified stop</option>
                {masterStops.filter((stop) => stop.is_verified && stop.is_active).map((stop) => (
                  <option value={stop.id} key={`origin-${stop.id}`}>{stop.name} — {stop.city_name}</option>
                ))}
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label" htmlFor="route-draft-destination">Destination bus stop</label>
              <select id="route-draft-destination" className="form-select" value={routeForm.destination_stop} required onChange={(event) => setRouteForm({ ...routeForm, destination_stop: event.target.value })}>
                <option value="">Select verified stop</option>
                {masterStops.filter((stop) => stop.is_verified && stop.is_active).map((stop) => (
                  <option value={stop.id} key={`destination-${stop.id}`}>{stop.name} — {stop.city_name}</option>
                ))}
              </select>
            </div>
            <div className="col-md-1">
              <label className="form-label" htmlFor="route-draft-distance">Distance (km)</label>
              <input id="route-draft-distance" className="form-control" type="number" min="0" step="0.01" value={routeForm.distance_km} onChange={(event) => setRouteForm({ ...routeForm, distance_km: event.target.value })} />
            </div>
            <div className="col-md-1">
              <label className="form-label" htmlFor="route-draft-duration">Estimated duration (minutes)</label>
              <input id="route-draft-duration" className="form-control" type="number" min="1" value={routeForm.estimated_duration_minutes} onChange={(event) => setRouteForm({ ...routeForm, estimated_duration_minutes: event.target.value })} />
            </div>
            <div className="col-md-2 d-grid align-self-end">
              <button type="submit" className="btn btn-bta-primary">Create draft</button>
            </div>
          </div>
          {masterStops.length === 0 && (
            <div className="small text-warning mt-2">No verified geography bus stops are available. Admin verification is required before route endpoints can be selected.</div>
          )}
        </form>
      )}

      <div className="row g-4">
        <div className="col-lg-5">
          <div className="bta-card p-4" aria-busy={loading}>
            <h2 className="h5 fw-bold">{routeListHeading} ({routes.length})</h2>
            {loading && <p className="text-muted" role="status">Loading routes…</p>}
            {routes.map((route) => (
              <button
                type="button"
                key={route.id}
                className="list-group-item list-group-item-action border rounded mb-2 p-3 w-100 text-start"
                onClick={() => openRoute(route)}
              >
                <div className="fw-semibold">{route.name}</div>
                <div className="small text-muted">{route.origin} → {route.destination} · {route.unique_identifier}</div>
                <span className={`badge ${route.approval_status === 'APPROVED' ? 'text-bg-success' : 'text-bg-warning'}`}>
                  {route.approval_status}
                </span>
                {!route.eligibility?.eligible && <span className="badge text-bg-danger ms-2">Incomplete</span>}
              </button>
            ))}
            {!loading && !error && routes.length === 0 && <p className="text-muted mb-0">No routes found.</p>}
            {routePagination?.total_pages > 1 && (
              <div className="d-flex justify-content-between align-items-center mt-3">
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary"
                  disabled={loading || routePagination.page <= 1}
                  onClick={() => loadRoutes(query, routePagination.page - 1)}
                >
                  Previous
                </button>
                <span className="small text-muted">
                  Page {routePagination.page} of {routePagination.total_pages} ({routePagination.count} routes)
                </span>
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary"
                  disabled={loading || routePagination.page >= routePagination.total_pages}
                  onClick={() => loadRoutes(query, routePagination.page + 1)}
                >
                  Next
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="col-lg-7">
          {selected ? (
            <div className="bta-card p-4">
              <div className="d-flex justify-content-between gap-3">
                <div>
                  <h2 className="h5 fw-bold">{selected.name}</h2>
                  <p className="text-muted mb-2">{selected.origin} → {selected.destination} · {selected.unique_identifier}</p>
                  <span className="badge text-bg-secondary">{selected.approval_status}</span>
                </div>
                {isAdmin && (
                  <div className="d-grid gap-2">
                    <button
                      type="button"
                      className="btn btn-sm btn-outline-success align-self-start"
                      onClick={approveRoute}
                      disabled={selected.approval_status === 'APPROVED' || !eligibility?.eligible}
                    >
                      {selected.approval_status === 'APPROVED' ? 'Approved' : 'Approve route'}
                    </button>
                    {selected.approval_status !== 'APPROVED' && (
                      <>
                        <label className="visually-hidden" htmlFor="route-rejection-reason">Rejection reason</label>
                        <input
                          id="route-rejection-reason"
                          className="form-control form-control-sm"
                          placeholder="Rejection reason"
                          value={routeRejectionReason}
                          onChange={(event) => setRouteRejectionReason(event.target.value)}
                          maxLength="1000"
                        />
                        <button type="button" className="btn btn-sm btn-outline-danger" onClick={rejectRoute}>
                          Reject route
                        </button>
                      </>
                    )}
                  </div>
                )}
                {!isAdmin && user?.role === 'OPERATOR' && selected.approval_status !== 'APPROVED' && (
                  <button
                    type="button"
                    className="btn btn-sm btn-outline-primary align-self-start"
                    onClick={submitRoute}
                    disabled={!eligibility?.eligible}
                  >
                    Submit for approval
                  </button>
                )}
              </div>

              {eligibility && (
                eligibility.eligible ? (
                  <div className="alert alert-success small">
                    Eligible: {eligibility.stop_count} distinct stops, {eligibility.intermediate_stop_count} intermediate,
                    {' '}{eligibility.verified_stop_count} verified, {eligibility.gps_verified_stop_count} GPS verified.
                  </div>
                ) : (
                  <div className="alert alert-warning small">
                    <strong>Not eligible for new journeys:</strong>
                    <ul className="mb-0 mt-2">
                      {eligibility.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                    </ul>
                  </div>
                )
              )}

              {isAdmin && selected.approval_status !== 'APPROVED' && (
                <div className="border rounded p-3 mb-4">
                  <h3 className="h6 fw-bold">Route verification evidence</h3>
                  <label className="form-label" htmlFor="route-evidence-name">Authoritative route source name</label>
                  <input id="route-evidence-name" className="form-control mb-2" maxLength="150" value={routeEvidenceName} onChange={(event) => setRouteEvidenceName(event.target.value)} placeholder="Official operator timetable" />
                  <label className="form-label" htmlFor="route-evidence-url">Authoritative route source URL</label>
                  <input id="route-evidence-url" className="form-control mb-2" type="url" value={routeEvidence} onChange={(event) => setRouteEvidence(event.target.value)} placeholder="https://official-source/route" />
                  <label className="form-label" htmlFor="route-evidence-notes">Verification notes/evidence</label>
                  <textarea id="route-evidence-notes" className="form-control mb-2" rows="2" maxLength="4000" value={routeNotes} onChange={(event) => setRouteNotes(event.target.value)} />
                  {isAdmin && (
                    <>
                      <label className="form-label" htmlFor="route-geometry-json">Verified GeoJSON LineString</label>
                      <textarea
                        id="route-geometry-json"
                        className="form-control font-monospace mb-2"
                        rows="5"
                        value={geometryJson}
                        onChange={(event) => setGeometryJson(event.target.value)}
                        placeholder='{"type":"LineString","coordinates":[[80.6,16.5],[78.4,17.4]]}'
                      />
                      <label className="form-label" htmlFor="geometry-source-name">Geometry source name</label>
                      <input id="geometry-source-name" className="form-control mb-2" maxLength="150" value={geometrySourceName} onChange={(event) => setGeometrySourceName(event.target.value)} />
                      <label className="form-label" htmlFor="geometry-source-url">Independent geometry source URL (optional if geometry omitted)</label>
                      <input id="geometry-source-url" className="form-control mb-2" type="url" value={geometryEvidence} onChange={(event) => setGeometryEvidence(event.target.value)} placeholder="https://source/verified-geometry" />
                    </>
                  )}
                  <button type="button" className="btn btn-outline-primary btn-sm" onClick={verifyRoute}>Record route verification</button>
                </div>
              )}

              {canEditStops && selected.approval_status !== 'APPROVED' && (
                <form className="row g-2 align-items-end border rounded p-3 mb-4" onSubmit={addStop}>
                  <div className="col-md-7">
                    <label className="form-label" htmlFor="route-stop-geography">Geography master stop</label>
                    <select id="route-stop-geography" className="form-select" value={stopForm.geography_stop} onChange={(event) => setStopForm({ ...stopForm, geography_stop: event.target.value })} required>
                      <option value="">Select an existing bus stop</option>
                      {masterStops.filter((stop) => stop.is_verified && stop.is_active).map((stop) => (
                        <option value={stop.id} key={stop.id}>{stop.name} — {stop.city_name}</option>
                      ))}
                    </select>
                  </div>
                  <div className="col-md-2">
                    <label className="form-label" htmlFor="route-stop-position">Position</label>
                    <input id="route-stop-position" className="form-control" type="number" min="1" value={stopForm.sequence || stops.length + 1} onChange={(event) => setStopForm({ ...stopForm, sequence: event.target.value })} required />
                  </div>
                  <div className="col-md-3"><button className="btn btn-bta-primary w-100" type="submit">Add stop</button></div>
                </form>
              )}

              {mapData && <div className="mb-4"><RouteMapPreview mapData={mapData} /></div>}
              {mapError && <div className="alert alert-warning small" role="alert">{mapError}</div>}
              {!mapData && !mapError && selected.approval_status !== 'APPROVED' && (
                <div className="alert alert-info small" role="status">Route map is hidden until approval and required verification. Stop GPS evidence can still be reviewed below.</div>
              )}
              {!mapData && !mapError && selected.approval_status === 'APPROVED' && (
                <div className="alert alert-secondary small" role="status">No verified route map coordinates are available for this route.</div>
              )}

              <h3 className="h6 fw-bold">Ordered stops ({stops.length})</h3>
              <ol className="ps-3">
                {stops.map((stop, index) => (
                  <li className="border-bottom py-3" key={stop.id}>
                    <div className="d-flex justify-content-between gap-2">
                      <div>
                        <strong>{stop.name}</strong>
                        <span className={`badge ms-2 ${stop.is_verified ? 'text-bg-success' : 'text-bg-warning'}`}>
                          {stop.is_verified ? 'Verified' : 'Needs verification'}
                        </span>
                        {stop.latitude && stop.longitude ? (
                          <span className="small text-muted d-block">GPS {stop.latitude}, {stop.longitude} · {stop.gps_status || 'UNKNOWN'}</span>
                        ) : <span className="small text-muted d-block">GPS not supplied</span>}
                        {stop.provenance && <a className="small d-block" href={stop.provenance} target="_blank" rel="noreferrer">Stop evidence</a>}
                        {stop.provenance_name && <span className="small d-block">Source: {stop.provenance_name}</span>}
                        {stop.verification_notes && <span className="small d-block">{stop.verification_notes}</span>}
                      </div>
                      {canEditStops && selected.approval_status !== 'APPROVED' && (
                        <div className="btn-group btn-group-sm align-self-start">
                          <button type="button" className="btn btn-outline-secondary" aria-label={`Move ${stop.name} up`} disabled={index === 0} onClick={() => reorderStops(index, index - 1)}>↑</button>
                          <button type="button" className="btn btn-outline-secondary" aria-label={`Move ${stop.name} down`} disabled={index === stops.length - 1} onClick={() => reorderStops(index, index + 1)}>↓</button>
                          <button type="button" className="btn btn-outline-danger" onClick={() => removeStop(stop)}>Remove</button>
                        </div>
                      )}
                    </div>
                    {isAdmin && selected.approval_status !== 'APPROVED' && !stop.is_verified && (
                      <div className="row g-2 mt-2">
                        <div className="col-md-3"><label className="visually-hidden" htmlFor={`stop-source-name-${stop.id}`}>Stop source name</label><input id={`stop-source-name-${stop.id}`} className="form-control form-control-sm" placeholder="Stop source name" value={stopEvidenceNames[stop.id] || ''} onChange={(event) => setStopEvidenceNames({ ...stopEvidenceNames, [stop.id]: event.target.value })} /></div>
                        <div className="col-md-3"><label className="visually-hidden" htmlFor={`stop-source-url-${stop.id}`}>Stop source URL</label><input id={`stop-source-url-${stop.id}`} className="form-control form-control-sm" type="url" placeholder="Stop source URL" value={stopEvidence[stop.id] || ''} onChange={(event) => setStopEvidence({ ...stopEvidence, [stop.id]: event.target.value })} /></div>
                        <div className="col-md-4"><label className="visually-hidden" htmlFor={`stop-verification-notes-${stop.id}`}>Verification notes</label><input id={`stop-verification-notes-${stop.id}`} className="form-control form-control-sm" placeholder="Verification notes" value={stopNotes[stop.id] || ''} onChange={(event) => setStopNotes({ ...stopNotes, [stop.id]: event.target.value })} /></div>
                        {stop.latitude && stop.longitude && (
                          <>
                            <div className="col-md-3"><label className="visually-hidden" htmlFor={`gps-source-name-${stop.id}`}>GPS source name</label><input id={`gps-source-name-${stop.id}`} className="form-control form-control-sm" placeholder="GPS source name" value={gpsSourceNames[stop.id] || ''} onChange={(event) => setGpsSourceNames({ ...gpsSourceNames, [stop.id]: event.target.value })} /></div>
                            <div className="col-md-3"><label className="visually-hidden" htmlFor={`gps-source-url-${stop.id}`}>GPS source URL</label><input id={`gps-source-url-${stop.id}`} className="form-control form-control-sm" type="url" placeholder="GPS source URL" value={gpsEvidence[stop.id] || ''} onChange={(event) => setGpsEvidence({ ...gpsEvidence, [stop.id]: event.target.value })} /></div>
                          </>
                        )}
                        <div className="col-md-2"><button type="button" className="btn btn-sm btn-outline-success w-100" onClick={() => verifyStop(stop)}>Verify</button></div>
                      </div>
                    )}
                  </li>
                ))}
              </ol>
            </div>
          ) : (
            <div className="bta-card p-4 text-muted">Select a route to review its status, ordered stops, map, and eligibility.</div>
          )}
        </div>
      </div>
    </div>
  );
}
