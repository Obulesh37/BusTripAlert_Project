import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../services/api'

export default function RegisterPage() {
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm_password: '' })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const submit = async (event) => {
    event.preventDefault()
    setError(''); setMessage('')
    if (!form.name || !form.email || !form.password || !form.confirm_password) return setError('All fields are required.')
    if (form.password !== form.confirm_password) return setError('Passwords do not match.')
    setLoading(true)
    try {
      await api.post('/auth/register/', form)
      setMessage('Account created successfully.')
      setTimeout(() => navigate('/login'), 800)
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
          <h1 className="h3 mb-4">Customer Registration</h1>
          {error && <div className="alert alert-danger">{error}</div>}
          {message && <div className="alert alert-success">{message}</div>}
          <form onSubmit={submit}>
            {[['name', 'Full name', 'text'], ['email', 'Email', 'email'], ['password', 'Password', 'password'], ['confirm_password', 'Confirm password', 'password']].map(([key, label, type]) => (
              <div key={key}>
                <label className="form-label">{label}</label>
                <input className="form-control mb-3" type={type} value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
              </div>
            ))}
            <button className="btn btn-primary w-100" disabled={loading}>{loading ? 'Creating account...' : 'Register'}</button>
          </form>
          <div className="text-center mt-3"><Link to="/login">Already have an account?</Link></div>
        </div>
      </div>
    </div>
  )
}
