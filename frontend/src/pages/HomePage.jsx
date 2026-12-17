import React from 'react';
import { Link, Navigate } from 'react-router-dom';
import ApiConnectionPanel from '../components/ApiConnectionPanel';
import { useAuth } from '../context/AuthContext';

export default function HomePage() {
  const { isAuthenticated, user, getDashboardPathForRole } = useAuth();

  if (isAuthenticated && user) {
    return <Navigate to={getDashboardPathForRole(user.role)} replace />;
  }

  return (
    <div className="container py-4 bta-home">
      <section className="bta-home-hero bta-card" aria-labelledby="home-heading">
        <div>
          <div className="bta-home-kicker">
            <i className="bi bi-signpost-2" aria-hidden="true" />
            A clearer way to plan bus journeys
          </div>
          <h1 id="home-heading">Know your route. Travel with confidence.</h1>
          <p>
            Find scheduled journeys between verified stops and manage travel
            information in one place. Availability depends on reviewed route
            and schedule data.
          </p>
          <div className="d-flex flex-wrap gap-2 mt-4">
            <Link to="/journeys" className="btn btn-bta-accent">
              <i className="bi bi-search me-2" aria-hidden="true" />
              Search journeys
            </Link>
            <Link to="/register" className="btn btn-outline-light">
              Create a passenger account
            </Link>
          </div>
          <div className="small text-white-50 mt-3">
            Operators can <Link to="/register/operator" className="text-white">apply for an account</Link>;
            approval is required before managing services.
          </div>
        </div>
        <div className="bta-home-visual" aria-hidden="true">
          <div>
            <i className="bi bi-bus-front-fill bta-home-visual-icon" />
            <div className="bta-home-visual-label">Verified stops · Approved services</div>
          </div>
        </div>
      </section>

      <section className="mb-5" aria-labelledby="home-benefits-heading">
        <div className="mb-3">
          <span className="bta-home-kicker bta-home-kicker--dark">
            Designed for clear decisions
          </span>
          <h2 className="h3 fw-bold mb-1" id="home-benefits-heading">One platform, distinct roles</h2>
          <p className="bta-muted-copy mb-0">
            Passenger discovery, operator tools and administrator review stay connected.
          </p>
        </div>
        <div className="row g-3">
          <div className="col-md-4">
            <article className="bta-card bta-feature-card">
              <span className="bta-feature-icon"><i className="bi bi-signpost-split" aria-hidden="true" /></span>
              <h3 className="h5 fw-bold">Search by stop</h3>
              <p className="bta-muted-copy mb-0">
                Compare eligible journeys using verified boarding and destination stops.
              </p>
            </article>
          </div>
          <div className="col-md-4">
            <article className="bta-card bta-feature-card">
              <span className="bta-feature-icon"><i className="bi bi-clipboard-check" aria-hidden="true" /></span>
              <h3 className="h5 fw-bold">Reviewed service data</h3>
              <p className="bta-muted-copy mb-0">
                Route and stop approval checks help keep unverified candidates out of customer search.
              </p>
            </article>
          </div>
          <div className="col-md-4">
            <article className="bta-card bta-feature-card">
              <span className="bta-feature-icon"><i className="bi bi-people" aria-hidden="true" /></span>
              <h3 className="h5 fw-bold">Role-based workspaces</h3>
              <p className="bta-muted-copy mb-0">
                Passengers, approved operators and administrators see tools suited to their role.
              </p>
            </article>
          </div>
        </div>
      </section>

      <section className="mb-5" aria-labelledby="service-status-heading">
        <ApiConnectionPanel />
      </section>
    </div>
  );
}
