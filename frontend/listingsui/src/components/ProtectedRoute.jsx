import { useAuth } from '../context/AuthContext'
import Login from './Login'

const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return (
      <div className="auth-loading">
        <div className="loading-spinner"></div>
        <p>Checking authentication...</p>
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Login onLoginSuccess={() => window.location.reload()} />
  }

  return children
}

export default ProtectedRoute
