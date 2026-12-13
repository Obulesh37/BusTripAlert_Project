import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import Navbar from './components/Navbar';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import AdminDashboard from './pages/AdminDashboard';
import DemoDashboard from './pages/DemoDashboard';
import DemoLoginPage from './pages/DemoLoginPage';
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import OperatorDashboard from './pages/OperatorDashboard';
import PassengerDashboard from './pages/PassengerDashboard';
import ProfilePage from './pages/ProfilePage';
import RegisterPage from './pages/RegisterPage';
import UnauthorizedPage from './pages/UnauthorizedPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Navbar />
        <main>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage defaultMode="PASSENGER" />} />
            <Route
              path="/register/operator"
              element={<RegisterPage defaultMode="OPERATOR" />}
            />
            <Route path="/demo-login" element={<DemoLoginPage />} />
            <Route path="/unauthorized" element={<UnauthorizedPage />} />

            <Route
              path="/dashboard/passenger"
              element={
                <ProtectedRoute allowedRoles={['PASSENGER']}>
                  <PassengerDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/operator"
              element={
                <ProtectedRoute allowedRoles={['OPERATOR']}>
                  <OperatorDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/admin"
              element={
                <ProtectedRoute allowedRoles={['ADMIN']}>
                  <AdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/dashboard/demo"
              element={
                <ProtectedRoute allowedRoles={['DEMO', 'ADMIN']}>
                  <DemoDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </BrowserRouter>
    </AuthProvider>
  );
}
