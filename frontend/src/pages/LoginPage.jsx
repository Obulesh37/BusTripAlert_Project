import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function LoginPage() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!form.email || !form.password) return setError('Email and password are required.')
    setLoading(true)
    try {
      const user = await login(form.email, form.password)
      if (user.role === 'admin') navigate('/admin')
      else if (user.role === 'operator') {
        navigate(user.operator_profile?.approval_status === 'approved' ? '/dashboard' : user.operator_profile?.approval_status === 'rejected' ? '/rejected' : '/pending-approval')
      } else if (user.role === 'demo') navigate('/demo')
      else navigate('/dashboard')
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Invalid email or password.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container py-5">
      <div className="card shadow-sm mx-auto form-card">
        <div className="card-body p-4">
          <h1 className="h3 mb-4">Login</h1>
          {error && <div className="alert alert-danger">{error}</div>}
          <form onSubmit={submit}>
            <label className="form-label">Email</label>
            <input className="form-control mb-3" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <label className="form-label">Password</label>
            <input className="form-control mb-3" type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            <button className="btn btn-primary w-100" disabled={loading}>{loading ? 'Signing in...' : 'Sign in'}</button>
          </form>
          <div className="text-center mt-3"><Link to="/register">Create customer account</Link></div>
          <div className="text-center mt-1"><Link to="/operator/register">Register as operator</Link></div>
        </div>
      </div>
    </div>
  )
}
