import { useEffect, useState } from 'react'
import api from '../services/api'

export default function AdminDashboardPage() {
  const [operators, setOperators] = useState([])
  const [users, setUsers] = useState([])
  const [error, setError] = useState('')

  const load = () => api.get('/auth/operators/')
    .then(({ data }) => setOperators(data))
    .catch((requestError) => setError(requestError.response?.data?.detail || 'Unable to load operators'))

  useEffect(() => {
    load()
    api.get('/auth/users/')
      .then(({ data }) => setUsers(data))
      .catch((requestError) => setError(requestError.response?.data?.detail || 'Unable to load users'))
  }, [])

  const action = async (operator, type) => {
    setError('')
    await api.post(`/auth/operators/${operator.id}/${type}/`, type === 'reject' ? { reason: 'Registration information needs review.' } : {})
    load()
  }

  const toggleActive = async (operator) => {
    await api.post(`/auth/operators/${operator.id}/activation/`, { is_active: !operator.is_active })
    load()
  }

  const updateUser = async (user, changes) => {
    setError('')
    try {
      await api.patch(`/auth/users/${user.id}/`, changes)
      const { data } = await api.get('/auth/users/')
      setUsers(data)
    } catch (requestError) {
      setError(requestError.response?.data?.detail || 'Unable to update user')
    }
  }

  return (
    <div className="container py-5">
      <h1 className="h3 mb-4">Admin Dashboard</h1>
      {error && <div className="alert alert-danger">{error}</div>}
      <h2 className="h5">Operator Management</h2>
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
      <h2 className="h5 mt-4">User Management</h2>
      <div className="table-responsive">
        <table className="table table-bordered bg-white">
          <thead><tr><th>Email</th><th>Role</th><th>Active</th><th>Actions</th></tr></thead>
          <tbody>
            {users.map((managedUser) => (
              <tr key={managedUser.id}>
                <td>{managedUser.email}</td>
                <td>
                  <select
                    className="form-select form-select-sm"
                    value={managedUser.role}
                    onChange={(event) => updateUser(managedUser, { role: event.target.value })}
                  >
                    <option value="customer">Customer</option>
                    <option value="operator">Operator</option>
                    <option value="admin">Admin</option>
                    <option value="demo">Internal Demo</option>
                  </select>
                </td>
                <td>{managedUser.is_active ? 'Yes' : 'No'}</td>
                <td>
                  <button
                    className="btn btn-secondary btn-sm"
                    onClick={() => updateUser(managedUser, { is_active: !managedUser.is_active })}
                  >
                    {managedUser.is_active ? 'Deactivate' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
