import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  customerJourneyApi,
  extractApiErrorMessage,
} from '../api/client';

function formatDateTime(value) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: 'full',
    timeStyle: 'short',
  });
}

export default function JourneyDetailsPage() {
  const { id } = useParams();
  const [journey, setJourney] = useState(null);
  const [stops, setStops] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadDetails() {
      setLoading(true);
      setError('');
      try {
        const [journeyResponse, stopsResponse] = await Promise.all([
          customerJourneyApi.detail(id),
          customerJourneyApi.stops(id),
        ]);
        if (active) {
          setJourney(journeyResponse.data?.data?.journey || null);
          setStops(stopsResponse.data?.data?.stops || []);
        }
      } catch (requestError) {
        if (active) {
          setError(extractApiErrorMessage(requestError, 'Could not load journey details.'));
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    loadDetails();
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) {
    return (
      <div className="container py-5 text-center text-secondary" role="status" aria-live="polite">
        Loading journey details…
      </div>
    );
  }

  return (
    <div className="container py-4">
      <Link to="/journeys" className="btn btn-sm btn-outline-secondary mb-3">
        <i className="bi bi-arrow-left me-1" /> Back to search
      </Link>
      {error && <div className="alert alert-danger" role="alert">{error}</div>}
      {!error && journey && (
        <>
          <header className="bta-hero-banner mb-4">
            <span className="badge bg-warning text-dark mb-2">Journey Details</span>
            <h1 className="h3 fw-bold mb-1">{journey.route.name}</h1>
            <p className="mb-0 text-white-50">{journey.route.origin} to {journey.route.destination}</p>
          </header>

          <div className="row g-3 mb-4">
            <div className="col-lg-4">
              <section className="bta-card p-4 h-100">
                <h2 className="h6 fw-bold">Bus</h2>
                <div className="fs-5 fw-semibold">{journey.bus.name}</div>
                <div className="text-muted">{journey.bus.registration_number}</div>
                <span className={`badge mt-3 ${journey.status === 'IN_PROGRESS' ? 'text-bg-success' : 'text-bg-primary'}`}>
                  {journey.status === 'IN_PROGRESS' ? 'In Progress' : 'Scheduled'}
                </span>
              </section>
            </div>
            <div className="col-lg-8">
              <section className="bta-card p-4 h-100">
                <h2 className="h6 fw-bold">Journey schedule</h2>
                <div className="row g-3">
                  <div className="col-md-6">
                    <div className="small text-muted">Boarding</div>
                    <div className="fw-semibold">{journey.boarding_stop.name}</div>
                    <div>{formatDateTime(journey.departure_at)}</div>
                  </div>
                  <div className="col-md-6">
                    <div className="small text-muted">Destination</div>
                    <div className="fw-semibold">{journey.destination_stop.name}</div>
                    <div>{formatDateTime(journey.arrival_at)}</div>
                  </div>
                </div>
              </section>
            </div>
          </div>

          <section className="bta-card p-4">
            <div className="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
              <div>
                <h2 className="h5 fw-bold mb-1">Ordered route stops</h2>
                <p className="small bta-muted-copy mb-0">
                  Live GPS tracking is not available for this journey.
                </p>
              </div>
            </div>
            <ol className="list-group list-group-numbered">
              {stops.map((stop) => {
                const highlighted = stop.is_boarding_stop || stop.is_destination_stop;
                return (
                  <li
                    className={`list-group-item d-flex justify-content-between align-items-center ${highlighted ? 'border-primary bg-light' : ''}`}
                    key={stop.id}
                  >
                    <div>
                      <span className="fw-semibold">{stop.name}</span>
                      {stop.is_boarding_stop && <span className="badge text-bg-success ms-2">Boarding</span>}
                      {stop.is_destination_stop && <span className="badge text-bg-primary ms-2">Destination</span>}
                    </div>
                    <span className="badge text-bg-light border text-dark">Stop {stop.sequence}</span>
                  </li>
                );
              })}
            </ol>
          </section>
        </>
      )}
      {!error && !journey && (
        <div className="bta-card p-4 text-center" role="status">
          <i className="bi bi-bus-front fs-2 text-secondary" aria-hidden="true" />
          <h1 className="h4 fw-bold mt-2">Journey unavailable</h1>
          <p className="bta-muted-copy mb-0">
            This journey may have been withdrawn or is no longer available for public viewing.
          </p>
        </div>
      )}
    </div>
  );
}
