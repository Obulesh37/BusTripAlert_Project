import { useEffect, useState } from 'react'
import api from '../services/api'

export default function AdminDashboardPage() {
  const [operators, setOperators] = useState([])
  const [error, setError] = useState('')

  const load = () => api.get('/auth/operators/')
    .then(({ data }) => setOperators(data))
    .catch((requestError) => setError(requestError.response?.data?.detail || 'Unable to load operators'))

  useEffect(() => { load() }, [])

  const action = async (operator, type) => {
    setError('')
    await api.post(`/auth/operators/${operator.id}/${type}/`, type === 'reject' ? { reason: 'Registration information needs review.' } : {})
    load()
  }

  const toggleActive = async (operator) => {
    await api.post(`/auth/operators/${operator.id}/activation/`, { is_active: !operator.is_active })
    load()
  }

  return (
    <div className="container py-5">
      <h1 className="h3 mb-4">Admin Dashboard</h1>
      {error && <div className="alert alert-danger">{error}</div>}
      <div className="table-responsive">
        <table className="table table-bordered bg-white">
          <thead><tr><th>Operator</th><th>Email</th><th>Status</th><th>Active</th><th>Actions</th></tr></thead>
          <tbody>
            {operators.map((operator) => (
              <tr key={operator.id}>
                <td>{operator.operator_name}</td><td>{operator.email}</td><td>{operator.approval_status}</td><td>{operator.is_active ? 'Yes' : 'No'}</td>
                <td>
                  <button className="btn btn-success btn-sm me-2" onClick={() => action(operator, 'approve')}>Approve</button>
                  <button className="btn btn-danger btn-sm me-2" onClick={() => action(operator, 'reject')}>Reject</button>
                  <button className="btn btn-secondary btn-sm" onClick={() => toggleActive(operator)}>{operator.is_active ? 'Deactivate' : 'Activate'}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
