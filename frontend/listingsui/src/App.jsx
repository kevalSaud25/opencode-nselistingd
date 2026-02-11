import { useState, useEffect } from 'react'
import './App.css'
import { AuthProvider, useAuth } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'

const API_BASE_URL = 'http://localhost:8000'

// Main App Component wrapped with AuthProvider
function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  )
}

// Inner component that uses auth context
function AppContent() {
  const { user, logout, isAuthenticated } = useAuth()
  
  const [currentView, setCurrentView] = useState('home')
  const [selectedMarketData, setSelectedMarketData] = useState('')
  const [selectedType, setSelectedType] = useState(null)
  const [listings, setListings] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [searchQuery, setSearchQuery] = useState('')
  const [itemsPerPage, setItemsPerPage] = useState(10)

  const [listingData, setListingData] = useState({
    available_types: ["ACTIVE", "FORTHCOMING", "RECENT"],
    counts: { "ACTIVE": 0, "FORTHCOMING": 0, "RECENT": 0 },
    last_updated: null,
    endpoints: { root: "/", by_type: "/listings/{listing_type}" }
  })

  // Fetch summary data when authenticated
  useEffect(() => {
    if (isAuthenticated) {
      const fetchSummary = async () => {
        try {
          const response = await fetch(`${API_BASE_URL}/`, {
            credentials: 'include'
          })
          if (response.ok) {
            const data = await response.json()
            setListingData(data)
          }
        } catch (err) {
          console.error('Failed to fetch summary:', err)
        }
      }
      fetchSummary()
    }
  }, [isAuthenticated])

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A'
    return new Date(dateString).toLocaleString()
  }

  const getStatusColor = (type) => {
    const colors = { 'ACTIVE': '#10b981', 'FORTHCOMING': '#3b82f6', 'RECENT': '#f59e0b' }
    return colors[type] || '#6b7280'
  }

  const fetchListings = async (type) => {
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`${API_BASE_URL}/listings/${type}`, {
        credentials: 'include'
      })
      if (!response.ok) {
        if (response.status === 401) {
          window.location.reload()
          return
        }
        throw new Error(`Failed to fetch listings: ${response.status}`)
      }
      const data = await response.json()
      setListings(data.data || [])
    } catch (err) {
      setError(err.message)
      setListings([])
    } finally {
      setLoading(false)
    }
  }

  const handleTypeSelect = (type) => {
    setSelectedType(type)
    setSearchQuery('')
    fetchListings(type)
    setCurrentPage(1)
  }

  const handleMarketDataSelect = (value) => {
    setSelectedMarketData(value)
    if (value === 'new-listings') {
      setCurrentView('listings')
    } else if (value === 'option-chain') {
      setCurrentView('option-chain')
    }
  }

  const handleGoHome = () => {
    setCurrentView('home')
    setSelectedMarketData('')
    setSelectedType(null)
    setSearchQuery('')
    setListings([])
  }

  const handleLogout = async () => {
    await logout()
    window.location.reload()
  }

  const filteredListings = listings.filter(listing =>
    listing.symbol?.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const totalPages = Math.ceil(filteredListings.length / itemsPerPage)
  const currentListings = filteredListings.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  )

  const goToPage = (page) => {
    if (page >= 1 && page <= totalPages) setCurrentPage(page)
  }

  const handleSearch = (e) => {
    setSearchQuery(e.target.value)
    setCurrentPage(1)
  }

  // Render Hero Section
  const renderHeroSection = () => (
    <div className="hero-section">
      <div className="hero-content">
        <h1 className="hero-title">Market Data</h1>
        <p className="hero-subtitle">
          Access comprehensive market data including new listings and option chains
        </p>
        <div className="market-data-dropdown-container">
          <label className="dropdown-label">Select Market Data Type:</label>
          <select 
            className="market-data-dropdown"
            value={selectedMarketData}
            onChange={(e) => handleMarketDataSelect(e.target.value)}
          >
            <option value="">-- Select an option --</option>
            <option value="new-listings">New Listings</option>
            <option value="option-chain">Option Chain</option>
          </select>
        </div>
        <div className="hero-features">
          <div className="feature-card">
            <div className="feature-icon">📈</div>
            <h3>New Listings</h3>
            <p>View active, forthcoming, and recent IPO listings</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">🔗</div>
            <h3>Option Chain</h3>
            <p>Access option chain data for derivatives trading</p>
          </div>
        </div>
      </div>
    </div>
  )

  // Render Option Chain Dashboard
  const renderOptionChain = () => (
    <div className="option-chain-view">
      <div className="section-header">
        <h2 className="section-title">Option Chain</h2>
        <button 
          className="back-home-btn"
          onClick={handleGoHome}
        >
          ← Back to Home
        </button>
      </div>
      <div className="coming-soon">
        <div className="coming-soon-icon">🚧</div>
        <h2>Coming Soon</h2>
        <p>Option Chain data will be available in a future update.</p>
        <button className="view-listings-btn" onClick={handleGoHome}>
          Return to Home
        </button>
      </div>
    </div>
  )

  const renderDashboard = () => (
    <>
      <div className="section-header">
        <h2 className="section-title">Listing Statistics</h2>
        <button className="back-home-btn" onClick={handleGoHome}>
          ← Back to Home
        </button>
      </div>
      <section className="stats-section">
        <div className="stats-grid">
          {listingData.available_types.map((type) => (
            <div key={type} className="stat-card" style={{ '--accent-color': getStatusColor(type) }}>
              <div className="stat-header">
                <span className="stat-type">{type}</span>
                <div className="status-indicator" style={{ backgroundColor: getStatusColor(type) }} />
              </div>
              <div className="stat-count">{listingData.counts[type] || 0}</div>
              <div className="stat-label">
                {type === 'ACTIVE' ? 'Currently Active' : type === 'FORTHCOMING' ? 'Upcoming Listings' : 'Recently Listed'}
              </div>
            </div>
          ))}
        </div>
      </section>
      <section className="endpoints-section">
        <div className="section-header">
          <h2 className="section-title">View Listings</h2>
          <button className="view-listings-btn" onClick={() => setCurrentView('listings-detail')}>
            Browse All Listings
          </button>
        </div>
        <div className="endpoints-list">
          {Object.entries(listingData.endpoints).map(([key, value]) => (
            <div key={key} className="endpoint-item">
              <div className="endpoint-method">GET</div>
              <div className="endpoint-path">{value}</div>
              <div className="endpoint-name">{key.replace(/_/g, ' ').toUpperCase()}</div>
            </div>
          ))}
        </div>
      </section>
    </>
  )

  const renderTypeSelection = () => (
    <div className="type-selection">
      <div className="listings-header">
        <button className="back-btn" onClick={() => setCurrentView('listings')}>
          ← Back to Dashboard
        </button>
        <h2 className="section-title">Select Listing Type</h2>
      </div>
      <div className="type-grid">
        {listingData.available_types.map((type) => (
          <button
            key={type}
            className="type-card"
            onClick={() => handleTypeSelect(type)}
            style={{ '--accent-color': getStatusColor(type) }}
          >
            <div className="type-header">
              <span className="type-name">{type}</span>
              <div className="status-indicator" style={{ backgroundColor: getStatusColor(type) }} />
            </div>
            <div className="type-count">{listingData.counts[type] || 0}</div>
            <div className="type-description">
              {type === 'ACTIVE' ? 'View currently active listings' : type === 'FORTHCOMING' ? 'View upcoming listings' : 'View recently listed companies'}
            </div>
          </button>
        ))}
      </div>
    </div>
  )

  const renderListings = () => (
    <div className="listings-view">
      <div className="listings-header">
        <button className="back-btn" onClick={() => setSelectedType(null)}>
          ← Back to Types
        </button>
        <h2 className="section-title">
          {selectedType} Listings
          <span className="count-badge">{filteredListings.length}</span>
        </h2>
      </div>
      <div className="search-container">
        <div className="search-box">
          <span className="search-icon">🔍</span>
          <input
            type="text"
            placeholder="Search by symbol (e.g., RELIANCE)"
            value={searchQuery}
            onChange={handleSearch}
            className="search-input"
            disabled={loading}
          />
          {searchQuery && (
            <button className="clear-search" onClick={() => { setSearchQuery(''); setCurrentPage(1) }}>
              ✕
            </button>
          )}
        </div>
        
        {/* Items per page selector */}
        <div className="items-per-page">
          <label htmlFor="items-per-page">Show:</label>
          <select
            id="items-per-page"
            value={itemsPerPage}
            onChange={(e) => {
              setItemsPerPage(Number(e.target.value))
              setCurrentPage(1) // Reset to first page when changing items per page
            }}
            disabled={loading}
          >
            <option value={5}>5 entries</option>
            <option value={10}>10 entries</option>
            <option value={20}>20 entries</option>
          </select>
        </div>
        
        <span className="search-results">
          {searchQuery && `${filteredListings.length} results found`}
        </span>
      </div>
      {loading && (
        <div className="loading-state">
          <div className="loading-spinner"></div>
          <p>Loading listings...</p>
        </div>
      )}
      {error && (
        <div className="error-state">
          <div className="error-icon">⚠️</div>
          <p>{error}</p>
          <button className="retry-btn" onClick={() => fetchListings(selectedType)}>Retry</button>
        </div>
      )}
      {!loading && !error && filteredListings.length > 0 ? (
        <>
          <div className="listings-table-container">
            <table className="listings-table">
              <thead>
                <tr>
                  <th>Symbol</th>
                  <th>Name</th>
                  <th>Series</th>
                  <th>ISIN</th>
                  <th>Listing Date</th>
                  <th>Instrument</th>
                </tr>
              </thead>
              <tbody>
                {currentListings.map((listing, index) => (
                  <tr key={index}>
                    <td className="symbol-cell">{listing.symbol}</td>
                    <td className="name-cell" title={listing.name}>{listing.name}</td>
                    <td className="series-cell">{listing.series}</td>
                    <td className="isin-cell">{listing.isin}</td>
                    <td className="date-cell">{listing.listing_date}</td>
                    <td><span className="instrument-badge">{listing.instrument}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalPages > 1 && (
            <div className="pagination">
              <button className="pagination-btn" onClick={() => goToPage(currentPage - 1)} disabled={currentPage === 1}>
                Previous
              </button>
              <div className="page-numbers">
                {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                  <button
                    key={page}
                    className={`page-number ${currentPage === page ? 'active' : ''}`}
                    onClick={() => goToPage(page)}
                  >
                    {page}
                  </button>
                ))}
              </div>
              <button className="pagination-btn" onClick={() => goToPage(currentPage + 1)} disabled={currentPage === totalPages}>
                Next
              </button>
            </div>
          )}
        </>
      ) : !loading && !error && (
        <div className="empty-state">
          <div className="empty-icon">📊</div>
          <p>{searchQuery ? `No listings found for "${searchQuery}"` : `No ${selectedType?.toLowerCase()} listings available`}</p>
        </div>
      )}
    </div>
  )

  const renderListingsView = () => {
    if (!selectedType) return renderTypeSelection()
    return renderListings()
  }

  const renderMainContent = () => {
    switch (currentView) {
      case 'home': return renderHeroSection()
      case 'listings': return renderDashboard()
      case 'listings-detail': return renderListingsView()
      case 'option-chain': return renderOptionChain()
      default: return renderHeroSection()
    }
  }

  return (
    <ProtectedRoute>
      <div className="app">
        <header className="header">
          <div className="header-content">
            <div className="logo">
              <div className="logo-icon">MSE</div>
              <div className="logo-text">
                <h1>Market Data Listing</h1>
                <span>Market Stock Exchange</span>
              </div>
            </div>
            <div className="header-actions">
              {currentView !== 'home' && (
                <button className="dashboard-btn" onClick={handleGoHome}>
                  Home
                </button>
              )}
              
              {/* User Info and Logout */}
              <div className="user-info">
                <div className="user-icon">{user?.charAt(0).toUpperCase()}</div>
                <span className="username">{user}</span>
              </div>
              
              <button className="logout-btn" onClick={handleLogout}>
                <span>🚪</span> Logout
              </button>
              
              <div className="last-updated">
                <span className="update-label">Last Updated</span>
                <span className="update-time">{formatDate(listingData.last_updated)}</span>
              </div>
            </div>
          </div>
        </header>
        <main className="main-content">
          {renderMainContent()}
        </main>
        <footer className="footer">
          <div className="footer-content">
            <p>MSE Market Data Listing Dashboard © 2026</p>
          </div>
        </footer>
      </div>
    </ProtectedRoute>
  )
}

export default App
