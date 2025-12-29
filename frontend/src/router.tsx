import { createBrowserRouter, Navigate } from 'react-router-dom'
import { lazy, Suspense } from 'react'
import { useAuthStore } from '@/stores'
import { MainLayout } from '@/components/layout'
import { PageLoading } from '@/components/ui'

// Lazy load pages for code splitting
const Login = lazy(() => import('@/pages/auth/Login').then(m => ({ default: m.default })))
const Register = lazy(() => import('@/pages/auth/Register').then(m => ({ default: m.default })))

const Dashboard = lazy(() => import('@/pages/Dashboard').then(m => ({ default: m.default })))
const EmailConnections = lazy(() => import('@/pages/EmailConnections').then(m => ({ default: m.default })))
const Query = lazy(() => import('@/pages/Query').then(m => ({ default: m.default })))
const Reports = lazy(() => import('@/pages/Reports').then(m => ({ default: m.default })))
const Analytics = lazy(() => import('@/pages/Analytics').then(m => ({ default: m.default })))
const Settings = lazy(() => import('@/pages/Settings').then(m => ({ default: m.default })))

// Protected Route Component
const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  
  return <>{children}</>
}

// Public Route Component (redirect if already authenticated)
const PublicRoute = ({ children }: { children: React.ReactNode }) => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />
  }
  
  return <>{children}</>
}

// Router configuration
export const router = createBrowserRouter([
  {
    path: '/',
    element: <Navigate to="/dashboard" replace />,
  },
  {
    path: '/login',
    element: (
      <Suspense fallback={<PageLoading />}>
        <PublicRoute>
          <Login />
        </PublicRoute>
      </Suspense>
    ),
  },
  {
    path: '/register',
    element: (
      <Suspense fallback={<PageLoading />}>
        <PublicRoute>
          <Register />
        </PublicRoute>
      </Suspense>
    ),
  },
  {
    path: '/dashboard',
    element: (
      <Suspense fallback={<PageLoading />}>
        <ProtectedRoute>
          <MainLayout>
            <Dashboard />
          </MainLayout>
        </ProtectedRoute>
      </Suspense>
    ),
  },
  {
    path: '/connections',
    element: (
      <Suspense fallback={<PageLoading />}>
        <ProtectedRoute>
          <MainLayout>
            <EmailConnections />
          </MainLayout>
        </ProtectedRoute>
      </Suspense>
    ),
  },
  {
    path: '/query',
    element: (
      <Suspense fallback={<PageLoading />}>
        <ProtectedRoute>
          <MainLayout>
            <Query />
          </MainLayout>
        </ProtectedRoute>
      </Suspense>
    ),
  },
  {
    path: '/reports',
    element: (
      <Suspense fallback={<PageLoading />}>
        <ProtectedRoute>
          <MainLayout>
            <Reports />
          </MainLayout>
        </ProtectedRoute>
      </Suspense>
    ),
  },
  {
    path: '/analytics',
    element: (
      <Suspense fallback={<PageLoading />}>
        <ProtectedRoute>
          <MainLayout>
            <Analytics />
          </MainLayout>
        </ProtectedRoute>
      </Suspense>
    ),
  },
  {
    path: '/settings',
    element: (
      <Suspense fallback={<PageLoading />}>
        <ProtectedRoute>
          <MainLayout>
            <Settings />
          </MainLayout>
        </ProtectedRoute>
      </Suspense>
    ),
  },
  {
    path: '*',
    element: <Navigate to="/dashboard" replace />,
  },
])
