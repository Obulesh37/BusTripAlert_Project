import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../services/api'

export default function OperatorRegisterPage() {
  const [form, setForm] = useState({ operator_name: '', contact_number: '', email: '', password: '', confirm_password: '' })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const submit = async (event) => {
    event.preventDefault()
    setError(''); setMessage('')
    if (Object.values(form).some((value) => !value)) return setError('All fields are required.')
    if (form.password !== form.confirm_password) return setError('Passwords do not match.')
    setLoading(true)
    try {
      await api.post('/auth/operator/register/', form)
      setMessage('Registration submitted. An admin must approve your account.')
      setTimeout(() => navigate('/login'), 1000)
    } catch (requestError) {
      setError(JSON.stringify(requestError.response?.data || 'Registration failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container py-5">
      <div className="card shadow-sm mx-auto form-card">
        <div className="card-body p-4">
          <h1 className="h3 mb-4">Operator Registration</h1>
          {error && <div className="alert alert-danger">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}
          <form onSubmit={submit}>
            {[['operator_name', 'Operator name', 'text'], ['contact_number', 'Contact number', 'tel'], ['email', 'Email', 'email'], ['password', 'Password', 'password'], ['confirm_password', 'Confirm password', 'password']].map(([key, label, type]) => (
              <div key={key}>
                <label className="form-label">{label}</label>
                <input className="form-control mb-3" type={type} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
              </div>
            ))}
            <button className="btn btn-primary w-100" disabled={loading}>{loading ? 'Submitting...' : 'Submit for approval'}</button>
          </form>
          <div className="text-center mt-3"><Link to="/login">Back to login</Link></div>
        </div>
      </div>
    </div>
  )
}
