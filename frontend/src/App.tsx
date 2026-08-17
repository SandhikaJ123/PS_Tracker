import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import Login from './auth/Login'
import Layout from './components/Layout'
import ClientsPage from './features/clients/ClientsPage'
import ProjectsPage from './features/projects/ProjectsPage'
import EmployeesPage from './features/employees/EmployeesPage'
import SOWsPage from './features/sows/SOWsPage'
import AssignmentsPage from './features/assignments/AssignmentsPage'
import TimesheetsPage from './features/timesheets/TimesheetsPage'
import AccessMappingsPage from './features/access/AccessMappingsPage'
import DashboardPage from './features/dashboard/DashboardPage'
import UsersPage from './features/users/UsersPage'
import SettingsPage from './features/settings/SettingsPage'
import InsightsPage from './features/insights/InsightsPage'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth()
  if (isLoading) return <div className="flex items-center justify-center h-screen">Loading...</div>
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <Layout>
              <Routes>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/clients" element={<ClientsPage />} />
                <Route path="/projects" element={<ProjectsPage />} />
                <Route path="/employees" element={<EmployeesPage />} />
                <Route path="/sows" element={<SOWsPage />} />
                <Route path="/assignments" element={<AssignmentsPage />} />
                <Route path="/timesheets" element={<TimesheetsPage />} />
                <Route path="/users" element={<UsersPage />} />
                <Route path="/access" element={<AccessMappingsPage />} />
                <Route path="/insights" element={<InsightsPage />} />
                <Route path="/settings" element={<SettingsPage />} />
              </Routes>
            </Layout>
          </ProtectedRoute>
        }
      />
    </Routes>
  )
}
