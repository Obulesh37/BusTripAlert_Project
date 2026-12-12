import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ role, children }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="container py-5 text-center">Loading...</div>
  if (!user) return <Navigate to="/login" replace />
  if (role && user.role !== role) return <Navigate to="/unauthorized" replace />
  if (user.role === 'operator') {
    const status = user.operator_profile?.approval_status
    if (status === 'pending') return <Navigate to="/pending-approval" replace />
    if (status === 'rejected') return <Navigate to="/rejected" replace />
  }
  return children || <Outlet />
}
