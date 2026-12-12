import { useAuth } from '../context/AuthContext'

export default function DashboardPage() {
  const { user } = useAuth()
  return (
    <div className="container py-5">
      <h1 className="h3 mb-3">{user?.role === 'operator' ? 'Operator' : 'Customer'} Dashboard</h1>
      <div className="card shadow-sm"><div className="card-body">
        <p className="mb-1">Welcome, <strong>{user?.email}</strong>.</p>
        <p className="text-muted mb-0">Your authenticated workspace is ready.</p>
      </div></div>
    </div>
  )
}
