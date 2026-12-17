import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { extractApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { login, getDashboardPathForRole } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const loggedInUser = await login(email, password);
      const fromPath = location.state?.from?.pathname;
      navigate(fromPath || getDashboardPathForRole(loggedInUser.role), {
        replace: true,
      });
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Invalid email or password.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container py-5 bta-auth-layout">
      <div className="row g-4 align-items-stretch justify-content-center">
        <div className="col-lg-5">
          <aside className="bta-auth-aside">
            <span className="bta-home-kicker bta-home-kicker--dark">
              <i className="bi bi-shield-check" aria-hidden="true" />
              Secure access
            </span>
            <h1 className="h2 fw-bold">Welcome back.</h1>
            <p className="bta-muted-copy">
              Sign in to open the workspace for your account. Your role determines
              which management tools are available.
            </p>
            <div className="d-flex align-items-start gap-3 mt-3">
              <i className="bi bi-person-check fs-4" aria-hidden="true" />
              <p className="small bta-muted-copy mb-0">
                Operator tools require administrator approval. Passenger and
                administrator access remain role-restricted.
              </p>
            </div>
          </aside>
        </div>
        <div className="col-lg-6">
          <section className="bta-card bta-auth-panel" aria-labelledby="login-heading">
            <h2 className="h3 fw-bold mb-1" id="login-heading">Sign in</h2>
            <p className="small bta-muted-copy mb-4">
              Use the email address linked to your account.
            </p>

            {error && <div className="alert alert-danger small" role="alert" aria-live="polite">{error}</div>}

            <form onSubmit={handleSubmit}>
              <div className="mb-3">
                <label className="form-label" htmlFor="login-email">Email address</label>
                <input
                  id="login-email"
                  type="email"
                  className="form-control"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoComplete="email"
                  inputMode="email"
                  placeholder="you@example.com"
                />
              </div>

              <div className="mb-4">
                <label className="form-label" htmlFor="login-password">Password</label>
                <input
                  id="login-password"
                  type="password"
                  className="form-control"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                  placeholder="Enter your password"
                />
              </div>

              <button
                type="submit"
                className="btn btn-bta-primary w-100"
                disabled={submitting}
                aria-busy={submitting}
              >
                {submitting ? 'Signing in…' : 'Sign in'}
              </button>
            </form>

            <div className="border-top mt-4 pt-3 small d-flex flex-wrap justify-content-between gap-2">
              <Link to="/register">Create a passenger account</Link>
              <Link to="/register/operator">Apply as an operator</Link>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
