import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { extractApiErrorMessage } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function RegisterPage({ defaultMode = 'PASSENGER' }) {
  const { registerPassenger, registerOperator } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState(defaultMode);
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone_number: '',
    password: '',
    confirm_password: '',
    company_name: '',
    license_number: '',
    contact_phone: '',
    headquarters_address: '',
  });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setMode(defaultMode);
  }, [defaultMode]);

  const handleChange = (field) => (e) => {
    setError('');
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    if (form.password !== form.confirm_password) {
      setError('Passwords do not match. Check both fields and try again.');
      return;
    }
    setSubmitting(true);

    try {
      if (mode === 'OPERATOR') {
        await registerOperator({
          name: form.name,
          email: form.email,
          phone_number: form.phone_number,
          password: form.password,
          confirm_password: form.confirm_password,
          company_name: form.company_name,
          license_number: form.license_number,
          contact_phone: form.contact_phone || form.phone_number,
          headquarters_address: form.headquarters_address,
        });
        setSuccess(
          'Operator registration submitted with PENDING approval status. You may sign in to view your status.'
        );
      } else {
        await registerPassenger({
          name: form.name,
          email: form.email,
          phone_number: form.phone_number,
          password: form.password,
          confirm_password: form.confirm_password,
        });
        setSuccess('Passenger registration successful! Redirecting to sign in...');
        setTimeout(() => navigate('/login'), 1200);
      }
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container py-5 bta-auth-layout">
      <div className="row g-4 align-items-stretch justify-content-center">
        <div className="col-lg-4">
          <aside className="bta-auth-aside">
            <span className="bta-home-kicker bta-home-kicker--dark">
              <i className="bi bi-person-plus" aria-hidden="true" />
              Create an account
            </span>
            <h1 className="h2 fw-bold">
              {mode === 'OPERATOR' ? 'Join as a transport operator.' : 'Make journey planning easier.'}
            </h1>
            <p className="bta-muted-copy mb-0">
              {mode === 'OPERATOR'
                ? 'Submit your operator details for administrator review. Operational tools unlock after approval.'
                : 'Register as a passenger to access your profile and saved journey selections.'}
            </p>
          </aside>
        </div>
        <div className="col-lg-8">
          <section className="bta-card bta-auth-panel bta-auth-panel--wide">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
              <div>
                <h2 className="h3 fw-bold mb-1">
                  {mode === 'OPERATOR' ? 'Bus Operator Registration' : 'Passenger Registration'}
                </h2>
                <p className="small bta-muted-copy mb-0">
                  {mode === 'OPERATOR'
                    ? 'Operator applications remain pending until an administrator reviews them.'
                    : 'Create a passenger account with your contact details.'}
                </p>
              </div>
              <div className="btn-group btn-group-sm" role="group" aria-label="Account type">
                <button
                  type="button"
                  className={`btn ${mode === 'PASSENGER' ? 'btn-bta-primary' : 'btn-outline-secondary'}`}
                  onClick={() => setMode('PASSENGER')}
                  aria-pressed={mode === 'PASSENGER'}
                >
                  Passenger
                </button>
                <button
                  type="button"
                  className={`btn ${mode === 'OPERATOR' ? 'btn-bta-primary' : 'btn-outline-secondary'}`}
                  onClick={() => setMode('OPERATOR')}
                  aria-pressed={mode === 'OPERATOR'}
                >
                  Operator
                </button>
              </div>
            </div>

            {error && <div className="alert alert-danger small" role="alert" aria-live="polite">{error}</div>}
            {success && <div className="alert alert-success small" role="status">{success}</div>}

            <form onSubmit={handleSubmit}>
              <div className="row g-3 mb-3">
                <div className="col-md-6">
                  <label className="form-label" htmlFor="register-name">Full name</label>
                  <input
                    id="register-name"
                    type="text"
                    className="form-control"
                    value={form.name}
                    onChange={handleChange('name')}
                    required
                    autoComplete="name"
                    maxLength="150"
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label" htmlFor="register-email">Email address</label>
                  <input
                    id="register-email"
                    type="email"
                    className="form-control"
                    value={form.email}
                    onChange={handleChange('email')}
                    required
                    autoComplete="email"
                    inputMode="email"
                  />
                </div>
              </div>

              <div className="mb-3">
                <label className="form-label" htmlFor="register-phone">Phone number</label>
                <input
                  id="register-phone"
                  type="tel"
                  className="form-control"
                  value={form.phone_number}
                  onChange={handleChange('phone_number')}
                  autoComplete="tel"
                  inputMode="tel"
                  placeholder="+91 9876543210"
                />
              </div>

              {mode === 'OPERATOR' && (
                <fieldset className="bta-registration-company mb-3">
                  <legend>
                    Operator Company Profile
                  </legend>
                  <div className="row g-3 mb-2">
                    <div className="col-md-6">
                      <label className="form-label" htmlFor="register-company">Company name</label>
                      <input
                        id="register-company"
                        type="text"
                        className="form-control"
                        value={form.company_name}
                        onChange={handleChange('company_name')}
                        required
                        autoComplete="organization"
                        maxLength="150"
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label" htmlFor="register-license">Transport license number</label>
                      <input
                        id="register-license"
                        type="text"
                        className="form-control"
                        value={form.license_number}
                        onChange={handleChange('license_number')}
                        required
                        maxLength="100"
                      />
                    </div>
                  </div>
                  <div className="row g-3">
                    <div className="col-md-6">
                      <label className="form-label" htmlFor="register-company-phone">Company support phone</label>
                      <input
                        id="register-company-phone"
                        type="tel"
                        className="form-control"
                        value={form.contact_phone}
                        onChange={handleChange('contact_phone')}
                        autoComplete="tel"
                        inputMode="tel"
                        placeholder="+91 9876543211"
                      />
                    </div>
                    <div className="col-md-6">
                      <label className="form-label" htmlFor="register-address">Headquarters address</label>
                      <input
                        id="register-address"
                        type="text"
                        className="form-control"
                        value={form.headquarters_address}
                        onChange={handleChange('headquarters_address')}
                        autoComplete="street-address"
                      />
                    </div>
                  </div>
                </fieldset>
              )}

              <div className="row g-3 mb-4">
                <div className="col-md-6">
                  <label className="form-label" htmlFor="register-password">Password</label>
                  <input
                    id="register-password"
                    type="password"
                    className="form-control"
                    value={form.password}
                    onChange={handleChange('password')}
                    required
                    autoComplete="new-password"
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label" htmlFor="register-confirm-password">Confirm password</label>
                  <input
                    id="register-confirm-password"
                    type="password"
                    className="form-control"
                    value={form.confirm_password}
                    onChange={handleChange('confirm_password')}
                    required
                    autoComplete="new-password"
                  />
                </div>
              </div>

              <button
                type="submit"
                className="btn btn-bta-accent w-100"
                disabled={submitting}
                aria-busy={submitting}
              >
                {submitting
                  ? 'Creating account…'
                  : mode === 'OPERATOR'
                    ? 'Submit operator application'
                    : 'Create passenger account'}
              </button>
            </form>

            <div className="text-center mt-3 small bta-muted-copy">
              Already registered? <Link to="/login">Sign In</Link>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
