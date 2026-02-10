import { useState } from 'react'
import './App.css'

const API_BASE_URL = 'http://localhost:8000'

function App() {
  const [currentView, setCurrentView] = useState('dashboard')
  const [selectedType, setSelectedType] = useState(null)
  const [listings, setListings] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [searchQuery, setSearchQuery] = useState('')
  const itemsPerPage = 10

  const [listingData] = useState({
    available_types: ["ACTIVE", "FORTHCOMING", "RECENT"],
    counts: {
      "ACTIVE": 0,
      "FORTHCOMING": 0,
      "RECENT": 50
    },
    last_updated: "2026-02-10T13:11:05.297713",
    endpoints: {
      root: "/",
      by_type: "/listings/{listing_type}",
      // by_type_and_date: "/listings/{listing_type}/{date}",
      // by_symbol: "/listings/symbol/{symbol}"
    }
  })

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString()
  }

  const getStatusColor = (type) => {
    const colors = {
      'ACTIVE': '#10b981',
      'FORTHCOMING': '#3b82f6',
      'RECENT': '#f59e0b'
    }
    return colors[type] || '#6b7280'
  }

  const fetchListings = async (type) => {
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`${API_BASE_URL}/listings/${type}`)
      if (!response.ok) {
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

  const filteredListings = listings.filter(listing =>
    listing.symbol.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const totalPages = Math.ceil(filteredListings.length / itemsPerPage)
  const currentListings = filteredListings.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  )

  const goToPage = (page) => {
    if (page >= 1 && page <= totalPages) {
      setCurrentPage(page)
    }
  }

  const handleSearch = (e) => {
    setSearchQuery(e.target.value)
    setCurrentPage(1)
  }

  const renderDashboard = () => (
    <>
      <section className="stats-section">
        <div className="section-header">
          <h2 className="section-title">Listing Statistics</h2>
          <button 
            className="view-listings-btn"
            onClick={() => setCurrentView('listings')}
          >
            View Listings
          </button>
        </div>
        <div className="stats-grid">
          {listingData.available_types.map((type) => (
            <div
              key={type}
              className="stat-card"
              style={{ '--accent-color': getStatusColor(type) }}
            >
              <div className="stat-header">
                <span className="stat-type">{type}</span>
                <div 
                  className="status-indicator"
                  style={{ backgroundColor: getStatusColor(type) }}
                />
              </div>
              <div className="stat-count">
                {listingData.counts[type]}
              </div>
              <div className="stat-label">
                {type === 'ACTIVE' ? 'Currently Active' : 
                 type === 'FORTHCOMING' ? 'Upcoming Listings' : 
                 'Recently Listed'}
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="endpoints-section">
        <h2 className="section-title">API Endpoints</h2>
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
      <h2 className="section-title">Select Listing Type</h2>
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
              <div 
                className="status-indicator"
                style={{ backgroundColor: getStatusColor(type) }}
              />
            </div>
            <div className="type-count">{listingData.counts[type]}</div>
            <div className="type-description">
              {type === 'ACTIVE' ? 'View currently active listings' : 
               type === 'FORTHCOMING' ? 'View upcoming listings' : 
               'View recently listed companies'}
            </div>
          </button>
        ))}
      </div>
    </div>
  )

  const renderListings = () => (
    <div className="listings-view">
      <div className="listings-header">
        <button 
          className="back-btn"
          onClick={() => setSelectedType(null)}
        >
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
            placeholder="Search by symbol (e.g., ISIFHLSDG)"
            value={searchQuery}
            onChange={handleSearch}
            className="search-input"
            disabled={loading}
          />
          {searchQuery && (
            <button 
              className="clear-search"
              onClick={() => {
                setSearchQuery('')
                setCurrentPage(1)
              }}
            >
              ✕
            </button>
          )}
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
          <button className="retry-btn" onClick={() => fetchListings(selectedType)}>
            Retry
          </button>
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
                    <td>
                      <span className="instrument-badge">
                        {listing.instrument}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {totalPages > 1 && (
            <div className="pagination">
              <button 
                className="pagination-btn"
                onClick={() => goToPage(currentPage - 1)}
                disabled={currentPage === 1}
              >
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
              
              <button 
                className="pagination-btn"
                onClick={() => goToPage(currentPage + 1)}
                disabled={currentPage === totalPages}
              >
                Next
              </button>
            </div>
          )}
        </>
      ) : !loading && !error && (
        <div className="empty-state">
          <div className="empty-icon">📊</div>
          <p>{searchQuery ? `No listings found for "${searchQuery}"` : `No ${selectedType.toLowerCase()} listings available`}</p>
        </div>
      )}
    </div>
  )

  const renderListingsView = () => (
    <div className="listings-container">
      {!selectedType ? renderTypeSelection() : renderListings()}
    </div>
  )

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <div className="logo-icon">NSE</div>
            <div className="logo-text">
              <h1>New Listings</h1>
              <span>National Stock Exchange</span>
            </div>
          </div>
          <div className="header-actions">
            {currentView !== 'dashboard' && (
              <button 
                className="dashboard-btn"
                onClick={() => {
                  setCurrentView('dashboard')
                  setSelectedType(null)
                  setSearchQuery('')
                }}
              >
                Dashboard
              </button>
            )}
            <div className="last-updated">
              <span className="update-label">Last Updated</span>
              <span className="update-time">{formatDate(listingData.last_updated)}</span>
            </div>
          </div>
        </div>
      </header>

      <main className="main-content">
        {currentView === 'dashboard' ? renderDashboard() : renderListingsView()}
      </main>

      <footer className="footer">
        <div className="footer-content">
          <p>NSE New Listings Dashboard © 2026</p>
        </div>
      </footer>
    </div>
  )
}

export default App
