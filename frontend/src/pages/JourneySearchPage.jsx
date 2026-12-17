import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  customerJourneyApi,
  extractApiErrorMessage,
  geographyApi,
} from '../api/client';

function localDateValue() {
  const now = new Date();
  const offset = now.getTimezoneOffset();
  return new Date(now.getTime() - offset * 60000).toISOString().slice(0, 10);
}

function formatDateTime(value) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });
}

const filters = [
  { value: 'all', label: 'All Buses' },
  { value: 'running', label: 'Running Now' },
  { value: 'upcoming', label: 'Upcoming' },
];

export default function JourneySearchPage() {
  const [stops, setStops] = useState([]);
  const [source, setSource] = useState('');
  const [destination, setDestination] = useState('');
  const [date, setDate] = useState(localDateValue);
  const [departureTime, setDepartureTime] = useState('');
  const [busSearch, setBusSearch] = useState('');
  const [activeFilter, setActiveFilter] = useState('all');
  const [journeys, setJourneys] = useState([]);
  const [pagination, setPagination] = useState(null);
  const [searched, setSearched] = useState(false);
  const [loadingStops, setLoadingStops] = useState(true);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState('');
  const [locationError, setLocationError] = useState('');

  const stopsById = useMemo(
    () => new Map(stops.map((stop) => [String(stop.id), stop])),
    [stops]
  );
  const selectedSource = stopsById.get(String(source));
  const selectedDestination = stopsById.get(String(destination));

  useEffect(() => {
    let active = true;
    async function loadStops() {
      setLoadingStops(true);
      setLocationError('');
      try {
        const firstResponse = await geographyApi.stops('', '', 1, '', 200);
        const firstData = firstResponse.data?.data || {};
        const allStops = firstData.stops || [];
        const totalPages = firstData.pagination?.total_pages || 1;
        if (totalPages > 1) {
          const otherPages = await Promise.all(
            Array.from({ length: totalPages - 1 }, (_, index) =>
              geographyApi.stops('', '', index + 2, '', 200)
            )
          );
          otherPages.forEach((response) => {
            allStops.push(...(response.data?.data?.stops || []));
          });
        }
        if (active) setStops(allStops);
      } catch (requestError) {
        if (active) {
          setLocationError(
            extractApiErrorMessage(requestError, 'Could not load verified stops.')
          );
        }
      } finally {
        if (active) setLoadingStops(false);
      }
    }
    loadStops();
    return () => {
      active = false;
    };
  }, []);

  const executeSearch = async (filter = activeFilter, page = 1) => {
    setError('');
    if (!source || !destination) {
      setError('Choose both a source and destination stop.');
      return;
    }
    if (source === destination) {
      setError('Source and destination must be different stops.');
      return;
    }
    if (!date || Number.isNaN(Date.parse(`${date}T00:00:00`))) {
      setError('Choose a valid journey date.');
      return;
    }
    setSearching(true);
    setActiveFilter(filter);
    setSearched(true);
    try {
      const response = await customerJourneyApi.search({
        source,
        destination,
        date,
        ...(departureTime ? { departure_time: departureTime } : {}),
        ...(busSearch.trim() ? { bus: busSearch.trim() } : {}),
        filter,
        page,
        page_size: 20,
      });
      setJourneys(response.data?.data?.journeys || []);
      setPagination(response.data?.data?.pagination || null);
    } catch (requestError) {
      setJourneys([]);
      setPagination(null);
      setError(extractApiErrorMessage(requestError, 'Journey search failed.'));
    } finally {
      setSearching(false);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    executeSearch('all');
  };

  const swapLocations = () => {
    setSource(destination);
    setDestination(source);
    setJourneys([]);
    setSearched(false);
    setError('');
  };

  return (
    <div className="container py-4">
      <header className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Customer Discovery</span>
        <h1 className="h3 fw-bold mb-1">Find Your Bus Journey</h1>
        <p className="mb-0 text-white-50">
          Search real operator journeys across verified stops and approved routes.
        </p>
      </header>

      <section className="bta-card p-3 p-md-4 mb-4" aria-busy={loadingStops || searching}>
        <form onSubmit={handleSubmit}>
          <div className="row g-3 align-items-end">
            <div className="col-lg-3 col-md-6">
              <label className="form-label fw-semibold" htmlFor="journey-source">From</label>
              <select
                id="journey-source"
                className="form-select"
                value={source}
                onChange={(event) => setSource(event.target.value)}
                required
                disabled={loadingStops || Boolean(locationError) || stops.length === 0}
              >
                <option value="">
                  {loadingStops
                    ? 'Loading verified stops...'
                    : locationError
                      ? 'Verified stops unavailable'
                      : stops.length === 0
                        ? 'No verified stops available'
                        : 'Select source stop'}
                </option>
                {stops.map((stop) => (
                  <option value={stop.id} key={stop.id}>
                    {stop.name} - {stop.city_name}, {stop.district_name}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-lg-1 col-md-6 d-flex justify-content-center">
              <button
                type="button"
                className="btn btn-outline-secondary"
                onClick={swapLocations}
                aria-label="Swap source and destination"
                title="Swap source and destination"
                disabled={!source && !destination}
              >
                <i className="bi bi-arrow-left-right" />
              </button>
            </div>
            <div className="col-lg-3 col-md-6">
              <label className="form-label fw-semibold" htmlFor="journey-destination">To</label>
              <select
                id="journey-destination"
                className="form-select"
                value={destination}
                onChange={(event) => setDestination(event.target.value)}
                required
                disabled={loadingStops || Boolean(locationError) || stops.length === 0}
              >
                <option value="">
                  {loadingStops
                    ? 'Loading verified stops...'
                    : locationError
                      ? 'Verified stops unavailable'
                      : stops.length === 0
                        ? 'No verified stops available'
                        : 'Select destination stop'}
                </option>
                {stops.map((stop) => (
                  <option value={stop.id} key={stop.id}>
                    {stop.name} - {stop.city_name}, {stop.district_name}
                  </option>
                ))}
              </select>
            </div>
            <div className="col-lg-2 col-md-6">
              <label className="form-label fw-semibold" htmlFor="journey-date">Journey date</label>
              <input
                id="journey-date"
                type="date"
                className="form-control"
                value={date}
                onChange={(event) => setDate(event.target.value)}
                required
              />
            </div>
            <div className="col-lg-2 col-md-6">
              <label className="form-label fw-semibold" htmlFor="departure-time">Depart after</label>
              <input
                id="departure-time"
                type="time"
                className="form-control"
                value={departureTime}
                onChange={(event) => setDepartureTime(event.target.value)}
              />
            </div>
            <div className="col-lg-3 col-md-6">
              <label className="form-label fw-semibold" htmlFor="bus-filter">Bus name or number</label>
              <input
                id="bus-filter"
                type="search"
                className="form-control"
                value={busSearch}
                onChange={(event) => setBusSearch(event.target.value)}
                placeholder="Search bus name or registration"
                maxLength={100}
              />
            </div>
            <div className="col-lg-3 col-md-6">
              <button
                className="btn btn-bta-primary w-100"
                type="submit"
                disabled={searching || loadingStops || Boolean(locationError) || stops.length === 0}
              >
                {searching ? 'Searching...' : <><i className="bi bi-search me-2" />Search Buses</>}
              </button>
            </div>
          </div>
          <p className="small text-muted mt-3 mb-0">
            Stops are verified geography records. A matching journey must travel from the selected source to the destination in route order.
          </p>
        </form>
      </section>

      {locationError && <div className="alert alert-danger" role="alert">{locationError}</div>}
      {!loadingStops && !locationError && stops.length === 0 && (
        <div className="alert alert-warning" role="status">
          No verified stops are available yet. Journey search will be available after authoritative geography has been reviewed and approved.
        </div>
      )}
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {selectedSource && selectedDestination && source === destination && (
        <div className="alert alert-warning" role="alert">Source and destination must be different stops.</div>
      )}

      <div className="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-3">
        <h2 className="h5 fw-bold mb-0">Available Journeys</h2>
        <div className="btn-group" role="group" aria-label="Journey status filter">
          {filters.map((filter) => (
            <button
              type="button"
              key={filter.value}
              className={`btn btn-sm ${activeFilter === filter.value ? 'btn-bta-primary' : 'btn-outline-secondary'}`}
              onClick={() => executeSearch(filter.value)}
              disabled={!searched || searching}
            >
              {filter.label}
            </button>
          ))}
        </div>
      </div>

      {activeFilter === 'running' && (
        <div className="alert alert-info py-2">
          Running journeys are those explicitly marked In Progress by the operator. Verified live GPS tracking is not available.
        </div>
      )}
      {searching && <div className="bta-card p-4 text-center text-secondary" role="status" aria-live="polite">Searching available journeys…</div>}
      {!searching && searched && journeys.length === 0 && !error && (
        <div className="bta-card p-4 text-center" role="status">
          <i className="bi bi-bus-front fs-2 text-secondary" />
          <h3 className="h6 fw-bold mt-2">No matching journeys found</h3>
          <p className="text-muted mb-0">
            No eligible journey covers this source-to-destination section on the selected date.
          </p>
        </div>
      )}
      {!searched && !searching && (
        <div className="bta-card p-4 text-center text-secondary" role="status">
          Select verified stops and a date to search actual journeys.
        </div>
      )}

      {!searching && journeys.length > 0 && (
        <>
          <div className="row g-3">
            {journeys.map((journey) => (
              <div className="col-12" key={journey.id}>
                <article className="bta-card p-3 p-md-4 h-100">
                  <div className="d-flex flex-wrap justify-content-between align-items-start gap-3">
                    <div>
                      <div className="d-flex align-items-center gap-2 mb-1">
                        <i className="bi bi-bus-front text-primary" />
                        <h3 className="h5 fw-bold mb-0">{journey.bus.name}</h3>
                      </div>
                      <span className="text-muted small">{journey.bus.registration_number}</span>
                      <div className="text-muted mt-2">{journey.route.name}</div>
                    </div>
                    <span className={`badge ${journey.status === 'IN_PROGRESS' ? 'text-bg-success' : 'text-bg-primary'}`}>
                      {journey.status === 'IN_PROGRESS' ? 'In Progress' : 'Scheduled'}
                    </span>
                  </div>
                  <div className="row align-items-center mt-3 g-3">
                    <div className="col-md-4">
                      <div className="small text-muted">From</div>
                      <div className="fw-semibold">{selectedSource?.name || journey.boarding_stop.name}</div>
                      <div>{formatDateTime(journey.departure_at)}</div>
                    </div>
                    <div className="col-md-1 text-center text-primary d-none d-md-block">
                      <i className="bi bi-arrow-right fs-4" />
                    </div>
                    <div className="col-md-4">
                      <div className="small text-muted">To</div>
                      <div className="fw-semibold">{selectedDestination?.name || journey.destination_stop.name}</div>
                      <div>{formatDateTime(journey.arrival_at)}</div>
                    </div>
                    <div className="col-md-3 text-md-end">
                      <Link className="btn btn-outline-primary" to={`/journeys/${journey.id}`}>
                        View Details <i className="bi bi-chevron-right ms-1" />
                      </Link>
                    </div>
                  </div>
                </article>
              </div>
            ))}
          </div>
          {pagination?.total_pages > 1 && (
            <nav className="d-flex justify-content-center align-items-center gap-3 mt-4" aria-label="Journey pages">
              <button
                className="btn btn-sm btn-outline-secondary"
                type="button"
                disabled={pagination.page <= 1 || searching}
                onClick={() => executeSearch(activeFilter, pagination.page - 1)}
              >
                Previous
              </button>
              <span className="small text-muted">Page {pagination.page} of {pagination.total_pages}</span>
              <button
                className="btn btn-sm btn-outline-secondary"
                type="button"
                disabled={pagination.page >= pagination.total_pages || searching}
                onClick={() => executeSearch(activeFilter, pagination.page + 1)}
              >
                Next
              </button>
            </nav>
          )}
        </>
      )}
    </div>
  );
}
