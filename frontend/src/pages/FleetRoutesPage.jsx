import React, { useEffect, useState } from 'react';
import { fleetApi, routeApi } from '../api/client';
import { extractApiErrorMessage } from '../api/client';
import LocationSearch from '../components/LocationSearch';
import { useAuth } from '../context/AuthContext';

export default function FleetRoutesPage() {
  const { user } = useAuth();
  const [buses, setBuses] = useState([]);
  const [routes, setRoutes] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [schedulePagination, setSchedulePagination] = useState(null);
  const [fleets, setFleets] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const [bus, setBus] = useState({
    registration_number: '',
    name: '',
    bus_type: 'NON_AC',
    total_seats: 40,
    status: 'ACTIVE',
    route: '',
  });
  const [fleet, setFleet] = useState({ name: '', description: '', status: 'ACTIVE' });
  const [fleetAssignment, setFleetAssignment] = useState({ fleet: '', bus: '' });
  const [route, setRoute] = useState({
    name: '',
    distance_km: '',
    estimated_duration_minutes: '',
  });
  const [schedule, setSchedule] = useState({
    route: '',
    bus: '',
    departure_at: '',
    arrival_at: '',
    fare: '',
  });
  const [originLocation, setOriginLocation] = useState(null);
  const [destinationLocation, setDestinationLocation] = useState(null);
  const [routeEndpointVersion, setRouteEndpointVersion] = useState(0);

  const load = async (schedulePage = 1) => {
    setLoading(true);
    setError('');
    try {
      const [busResponse, routeResponse, scheduleResponse, fleetResponse] = await Promise.all([
        fleetApi.list(),
        routeApi.list(),
        routeApi.listSchedules(schedulePage),
        fleetApi.listFleets(),
      ]);
      setBuses(busResponse.data?.data?.buses || []);
      setRoutes(routeResponse.data?.data?.routes || []);
      setSchedules(scheduleResponse.data?.data?.schedules || []);
      setSchedulePagination(scheduleResponse.data?.data?.pagination || null);
      setFleets(fleetResponse.data?.data?.fleets || []);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load fleet and route data.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const createBus = async (event) => {
    event.preventDefault();
    setError('');
    setMessage('');
    try {
      await fleetApi.create({
        ...bus,
        total_seats: Number(bus.total_seats),
        route: bus.route ? Number(bus.route) : null,
        seat_layout: {},
        amenities: [],
      });
      setMessage('Bus created successfully.');
      setBus({ registration_number: '', name: '', bus_type: 'NON_AC', total_seats: 40, status: 'ACTIVE', route: '' });
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create bus.'));
    }
  };

  const createFleet = async (event) => {
    event.preventDefault();
    setError('');
    setMessage('');
    try {
      await fleetApi.createFleet(fleet);
      setMessage('Fleet created successfully.');
      setFleet({ name: '', description: '', status: 'ACTIVE' });
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create fleet.'));
    }
  };

  const assignBusToFleet = async (event) => {
    event.preventDefault();
    setError('');
    setMessage('');
    if (!fleetAssignment.fleet || !fleetAssignment.bus) {
      setError('Select both a fleet and a bus.');
      return;
    }
    try {
      await fleetApi.assignBus(Number(fleetAssignment.fleet), Number(fleetAssignment.bus));
      setMessage('Bus assigned to fleet successfully.');
      setFleetAssignment({ fleet: '', bus: '' });
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not assign bus to fleet.'));
    }
  };

  const deactivateBus = async (busId) => {
    const target = buses.find((item) => item.id === busId);
    if (!window.confirm(`Retire bus ${target?.registration_number || ''}? It will no longer be available for new operations.`)) {
      return;
    }
    setError('');
    setMessage('');
    try {
      await fleetApi.update(busId, { status: 'RETIRED', is_active: false });
      setMessage('Bus retired successfully.');
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not deactivate bus.'));
    }
  };

  const removeBusFromFleet = async (fleetId, busId) => {
    const target = fleets.find((item) => item.id === fleetId)?.buses?.find((item) => item.id === busId);
    if (!window.confirm(`Remove bus ${target?.registration_number || ''} from this fleet?`)) {
      return;
    }
    setError('');
    setMessage('');
    try {
      await fleetApi.removeBus(fleetId, busId);
      setMessage('Bus removed from fleet successfully.');
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not remove bus from fleet.'));
    }
  };

  const deactivateFleet = async (fleetId) => {
    const target = fleets.find((item) => item.id === fleetId);
    if (!window.confirm(`Deactivate fleet ${target?.name || ''}?`)) {
      return;
    }
    setError('');
    setMessage('');
    try {
      await fleetApi.removeFleet(fleetId);
      setMessage('Fleet deactivated successfully.');
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not deactivate fleet.'));
    }
  };

  const createRoute = async (event) => {
    event.preventDefault();
    setError('');
    setMessage('');
    if (!originLocation || !destinationLocation) {
      setError('Choose both route endpoints from the verified geography database.');
      return;
    }
    try {
      await routeApi.create({
        ...route,
        origin: originLocation.name,
        destination: destinationLocation.name,
        distance_km: route.distance_km === '' ? null : Number(route.distance_km),
        estimated_duration_minutes: route.estimated_duration_minutes === ''
          ? null
          : Number(route.estimated_duration_minutes),
      });
      setMessage('Route created successfully.');
      setRoute({ name: '', distance_km: '', estimated_duration_minutes: '' });
      setOriginLocation(null);
      setDestinationLocation(null);
      setRouteEndpointVersion((version) => version + 1);
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create route.'));
    }
  };

  const createSchedule = async (event) => {
    event.preventDefault();
    setError('');
    setMessage('');
    try {
      await routeApi.createSchedule({
        route: Number(schedule.route),
        bus: Number(schedule.bus),
        departure_at: schedule.departure_at,
        arrival_at: schedule.arrival_at,
        fare: schedule.fare,
      });
      setMessage('Trip schedule created successfully.');
      setSchedule({ route: '', bus: '', departure_at: '', arrival_at: '', fare: '' });
      await load();
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not create trip schedule.'));
    }
  };

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Operations workspace</span>
        <h1 className="h3 fw-bold mb-1">Fleet, Routes & Trip Schedules</h1>
        <p className="mb-0 text-white-50">Manage service resources and review their current operating status.</p>
      </div>
      {loading && <div className="alert alert-info" role="status">Loading operations data…</div>}
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {message && <div className="alert alert-success" role="status">{message}</div>}

      {user?.role === 'OPERATOR' && (
        <div className="row g-4 mb-4">
          <div className="col-lg-6">
            <div className="bta-card p-4">
              <h2 className="h5 fw-bold">Add Bus</h2>
              <form onSubmit={createBus} className="row g-3">
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-bus-registration">Registration number</label><input id="fleet-bus-registration" className="form-control" value={bus.registration_number} onChange={(e) => setBus({ ...bus, registration_number: e.target.value })} autoComplete="off" maxLength="30" required /></div>
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-bus-name">Bus name</label><input id="fleet-bus-name" className="form-control" value={bus.name} onChange={(e) => setBus({ ...bus, name: e.target.value })} maxLength="100" required /></div>
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-bus-type">Bus type</label><select id="fleet-bus-type" className="form-select" value={bus.bus_type} onChange={(e) => setBus({ ...bus, bus_type: e.target.value })}><option value="NON_AC">Non AC</option><option value="AC">AC</option><option value="SLEEPER">Sleeper</option><option value="SEMI_SLEEPER">Semi-Sleeper</option><option value="MINI">Mini Bus</option></select></div>
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-bus-seats">Total seats</label><input id="fleet-bus-seats" className="form-control" type="number" min="1" value={bus.total_seats} onChange={(e) => setBus({ ...bus, total_seats: e.target.value })} required /></div>
                <div className="col-md-6">
                  <label className="form-label" htmlFor="fleet-bus-status">Operating status</label>
                  <select id="fleet-bus-status" className="form-select" value={bus.status} onChange={(e) => setBus({ ...bus, status: e.target.value })}>
                    <option value="ACTIVE">Active</option>
                    <option value="INACTIVE">Inactive</option>
                    <option value="MAINTENANCE">Maintenance</option>
                    <option value="UNAVAILABLE">Unavailable</option>
                  </select>
                </div>
                <div className="col-md-6">
                  <label className="form-label" htmlFor="fleet-bus-route">Approved route (optional)</label>
                  <select id="fleet-bus-route" className="form-select" value={bus.route} onChange={(e) => setBus({ ...bus, route: e.target.value })}>
                    <option value="">No route assigned</option>
                    {routes.filter((item) => item.approval_status === 'APPROVED' && item.eligibility?.eligible).map((item) => (
                      <option value={item.id} key={item.id}>{item.name}</option>
                    ))}
                  </select>
                </div>
                <div className="col-12"><button className="btn btn-bta-primary" type="submit">Create Bus</button></div>
              </form>
            </div>
          </div>
          <div className="col-lg-6">
            <div className="bta-card p-4">
              <h2 className="h5 fw-bold">Add Route</h2>
              <form onSubmit={createRoute} className="row g-3">
                <div className="col-md-12"><label className="form-label" htmlFor="fleet-route-name">Route name</label><input id="fleet-route-name" className="form-control" value={route.name} onChange={(e) => setRoute({ ...route, name: e.target.value })} maxLength="150" required /></div>
                <div className="col-md-6">
                  <LocationSearch
                    key={`origin-${routeEndpointVersion}`}
                    label="Origin (verified geography)"
                    onChange={setOriginLocation}
                    onQueryChange={() => setOriginLocation(null)}
                  />
                </div>
                <div className="col-md-6">
                  <LocationSearch
                    key={`destination-${routeEndpointVersion}`}
                    label="Destination (verified geography)"
                    onChange={setDestinationLocation}
                    onQueryChange={() => setDestinationLocation(null)}
                  />
                </div>
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-route-distance">Distance (km, optional if unknown)</label><input id="fleet-route-distance" className="form-control" type="number" min="0" step="0.1" value={route.distance_km} onChange={(e) => setRoute({ ...route, distance_km: e.target.value })} /></div>
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-route-duration">Estimated duration (minutes, optional if unknown)</label><input id="fleet-route-duration" className="form-control" type="number" min="1" value={route.estimated_duration_minutes} onChange={(e) => setRoute({ ...route, estimated_duration_minutes: e.target.value })} /></div>
                <div className="col-12"><button className="btn btn-bta-primary" type="submit">Create Route</button></div>
              </form>
            </div>
          </div>
        </div>
      )}

      {user?.role === 'OPERATOR' && (
        <div className="row g-4 mb-4">
          <div className="col-lg-6">
            <div className="bta-card p-4">
              <h2 className="h5 fw-bold">Create Fleet</h2>
              <form onSubmit={createFleet} className="row g-3">
                <div className="col-md-6"><label className="form-label" htmlFor="fleet-name">Fleet name</label><input id="fleet-name" className="form-control" value={fleet.name} onChange={(e) => setFleet({ ...fleet, name: e.target.value })} maxLength="100" required /></div>
                <div className="col-md-6">
                  <label className="form-label" htmlFor="fleet-status">Fleet status</label>
                  <select id="fleet-status" className="form-select" value={fleet.status} onChange={(e) => setFleet({ ...fleet, status: e.target.value })}>
                    <option value="ACTIVE">Active</option>
                    <option value="INACTIVE">Inactive</option>
                    <option value="MAINTENANCE">Maintenance</option>
                  </select>
                </div>
                <div className="col-12"><label className="form-label" htmlFor="fleet-description">Description (optional)</label><input id="fleet-description" className="form-control" value={fleet.description} onChange={(e) => setFleet({ ...fleet, description: e.target.value })} maxLength="255" /></div>
                <div className="col-12"><button className="btn btn-bta-primary" type="submit">Create Fleet</button></div>
              </form>
            </div>
          </div>
          <div className="col-lg-6">
            <div className="bta-card p-4">
              <h2 className="h5 fw-bold">Assign Bus to Fleet</h2>
              <form onSubmit={assignBusToFleet} className="row g-3">
                <div className="col-md-6">
                  <label className="form-label" htmlFor="fleet-assignment-fleet">Fleet</label>
                  <select id="fleet-assignment-fleet" className="form-select" value={fleetAssignment.fleet} onChange={(e) => setFleetAssignment({ ...fleetAssignment, fleet: e.target.value })} required>
                    <option value="">Select fleet</option>
                    {fleets.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
                  </select>
                </div>
                <div className="col-md-6">
                  <label className="form-label" htmlFor="fleet-assignment-bus">Bus</label>
                  <select id="fleet-assignment-bus" className="form-select" value={fleetAssignment.bus} onChange={(e) => setFleetAssignment({ ...fleetAssignment, bus: e.target.value })} required>
                    <option value="">Select bus</option>
                    {buses.map((item) => <option value={item.id} key={item.id}>{item.registration_number}</option>)}
                  </select>
                </div>
                <div className="col-12"><button className="btn btn-bta-primary" type="submit">Assign Bus</button></div>
              </form>
            </div>
          </div>
        </div>
      )}

      {user?.role === 'OPERATOR' && (
        <div className="bta-card p-4 mb-4">
          <h2 className="h5 fw-bold">Create Trip Schedule</h2>
          <form onSubmit={createSchedule} className="row g-3">
            <div className="col-md-3">
              <label className="form-label" htmlFor="schedule-route">Approved route</label>
              <select id="schedule-route" className="form-select" value={schedule.route} onChange={(e) => setSchedule({ ...schedule, route: e.target.value })} required>
                <option value="">Select route</option>
                {routes.filter((item) => item.approval_status === 'APPROVED' && item.eligibility?.eligible).map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
              </select>
            </div>
            <div className="col-md-3">
              <label className="form-label" htmlFor="schedule-bus">Bus</label>
              <select id="schedule-bus" className="form-select" value={schedule.bus} onChange={(e) => setSchedule({ ...schedule, bus: e.target.value })} required>
                <option value="">Select bus</option>
                {buses.map((item) => <option value={item.id} key={item.id}>{item.registration_number}</option>)}
              </select>
            </div>
            <div className="col-md-2"><label className="form-label" htmlFor="schedule-departure">Departure</label><input id="schedule-departure" className="form-control" type="datetime-local" value={schedule.departure_at} onChange={(e) => setSchedule({ ...schedule, departure_at: e.target.value })} required /></div>
            <div className="col-md-2"><label className="form-label" htmlFor="schedule-arrival">Arrival</label><input id="schedule-arrival" className="form-control" type="datetime-local" value={schedule.arrival_at} onChange={(e) => setSchedule({ ...schedule, arrival_at: e.target.value })} required /></div>
            <div className="col-md-1"><label className="form-label" htmlFor="schedule-fare">Fare</label><input id="schedule-fare" className="form-control" type="number" min="0" step="0.01" value={schedule.fare} onChange={(e) => setSchedule({ ...schedule, fare: e.target.value })} required /></div>
            <div className="col-md-1 d-grid"><button className="btn btn-bta-primary" type="submit">Create</button></div>
          </form>
        </div>
      )}

      <div className="row g-4">
        <div className="col-lg-6">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">Buses ({buses.length})</h2>
            {buses.map((item) => (
              <div className="border-bottom py-2 d-flex justify-content-between align-items-center gap-2" key={item.id}>
                <div>
                  <strong>{item.registration_number}</strong> - {item.name} ({item.total_seats} seats)
                  <div className="small text-muted">{item.route_name || 'No route assigned'}</div>
                </div>
                <div className="d-flex align-items-center gap-2">
                  <span className="badge text-bg-secondary">{item.status}</span>
                  {user?.role === 'OPERATOR' && item.status !== 'RETIRED' && (
                    <button type="button" className="btn btn-sm btn-outline-danger" aria-label={`Retire bus ${item.registration_number}`} onClick={() => deactivateBus(item.id)}>Retire</button>
                  )}
                </div>
              </div>
            ))}
            {!loading && !error && buses.length === 0 && <p className="text-muted mb-0">No buses registered.</p>}
          </div>
        </div>
        <div className="col-lg-6">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">Routes ({routes.length})</h2>
            {routes.map((item) => <div className="border-bottom py-2" key={item.id}><strong>{item.name}</strong>: {item.origin} - {item.destination} ({item.distance_km} km)</div>)}
            {!loading && !error && routes.length === 0 && <p className="text-muted mb-0">No routes registered.</p>}
          </div>
        </div>
        <div className="col-12">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">Fleets ({fleets.length})</h2>
            {fleets.map((item) => (
              <div className="border-bottom py-2" key={item.id}>
                <div className="d-flex justify-content-between align-items-center gap-2">
                  <div>
                    <strong>{item.name}</strong> - {item.description || 'No description'}
                    <span className="badge text-bg-secondary ms-2">{item.status}</span>
                    <div className="small text-muted">{item.buses?.length || 0} assigned buses</div>
                  </div>
                  {user?.role === 'OPERATOR' && item.is_active && (
                    <button type="button" className="btn btn-sm btn-outline-danger" aria-label={`Deactivate fleet ${item.name}`} onClick={() => deactivateFleet(item.id)}>Deactivate</button>
                  )}
                </div>
                {item.buses?.map((assignedBus) => (
                  <div className="small d-flex justify-content-between align-items-center border-top mt-2 pt-2" key={assignedBus.id}>
                    <span>{assignedBus.registration_number}</span>
                    {user?.role === 'OPERATOR' && (
                      <button type="button" className="btn btn-sm btn-outline-secondary" aria-label={`Remove bus ${assignedBus.registration_number} from ${item.name}`} onClick={() => removeBusFromFleet(item.id, assignedBus.id)}>Remove</button>
                    )}
                  </div>
                ))}
              </div>
            ))}
            {!loading && !error && fleets.length === 0 && <p className="text-muted mb-0">No fleets registered.</p>}
          </div>
        </div>
        <div className="col-12">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">Trip Schedules ({schedulePagination?.count ?? schedules.length})</h2>
            {schedules.map((item) => <div className="border-bottom py-2" key={item.id}><strong>{item.route_name}</strong> on {item.bus_name}: {new Date(item.departure_at).toLocaleString()} - {new Date(item.arrival_at).toLocaleString()} <span className="badge text-bg-secondary">{item.status}</span></div>)}
            {!loading && !error && schedules.length === 0 && <p className="text-muted mb-0">No trip schedules registered.</p>}
            {schedulePagination?.total_pages > 1 && (
              <nav className="d-flex justify-content-center align-items-center gap-3 mt-3" aria-label="Trip schedule pages">
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary"
                  disabled={schedulePagination.page <= 1 || loading}
                  onClick={() => load(schedulePagination.page - 1)}
                >
                  Previous
                </button>
                <span className="small text-muted">
                  Page {schedulePagination.page} of {schedulePagination.total_pages}
                </span>
                <button
                  type="button"
                  className="btn btn-sm btn-outline-secondary"
                  disabled={schedulePagination.page >= schedulePagination.total_pages || loading}
                  onClick={() => load(schedulePagination.page + 1)}
                >
                  Next
                </button>
              </nav>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
