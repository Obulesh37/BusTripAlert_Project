import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import Layout from './layouts/Layout'
import HealthPage from './pages/HealthPage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import OperatorRegisterPage from './pages/OperatorRegisterPage'
import DashboardPage from './pages/DashboardPage'
import StatusPage from './pages/StatusPage'
import UnauthorizedPage from './pages/UnauthorizedPage'
import AdminDashboardPage from './pages/AdminDashboardPage'
import DemoPage from './pages/DemoPage'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Navigate to="/health" replace />} />
            <Route path="/health" element={<HealthPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/operator/register" element={<OperatorRegisterPage />} />
            <Route path="/unauthorized" element={<UnauthorizedPage />} />
            <Route path="/dashboard" element={<ProtectedRoute role="customer"><DashboardPage /></ProtectedRoute>} />
            <Route path="/operator" element={<ProtectedRoute role="operator" operatorApproved><DashboardPage /></ProtectedRoute>} />
            <Route path="/pending-approval" element={<ProtectedRoute role="operator" operatorStatus="pending"><StatusPage status="pending" /></ProtectedRoute>} />
            <Route path="/rejected" element={<ProtectedRoute role="operator" operatorStatus="rejected"><StatusPage status="rejected" /></ProtectedRoute>} />
            <Route path="/admin" element={<ProtectedRoute role="admin"><AdminDashboardPage /></ProtectedRoute>} />
            <Route path="/demo" element={<ProtectedRoute role="demo"><DemoPage /></ProtectedRoute>} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
