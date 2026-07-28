import { BrowserRouter as Router, Routes, Route, NavLink, Navigate, useLocation } from 'react-router-dom';
import { useState, useEffect } from 'react';
import Queue from './pages/Queue';
import ReviewDetail from './pages/ReviewDetail';
import Dashboard from './pages/Dashboard';
import Login from './pages/Login';
import Register from './pages/Register';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LogOut } from 'lucide-react';

/* ── Sun icon ── */
const SunIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="5"/>
    <line x1="12" y1="1"  x2="12" y2="3"/>
    <line x1="12" y1="21" x2="12" y2="23"/>
    <line x1="4.22" y1="4.22"  x2="5.64" y2="5.64"/>
    <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/>
    <line x1="1"  y1="12" x2="3"  y2="12"/>
    <line x1="21" y1="12" x2="23" y2="12"/>
    <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/>
    <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
  </svg>
);

/* ── Moon icon ── */
const MoonIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
  </svg>
);

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <>{children}</>;
}

function MainApp() {
  const [isDark, setIsDark] = useState<boolean>(() => {
    const saved = localStorage.getItem('theme');
    return saved ? saved === 'dark' : true;
  });

  const { isAuthenticated, logout, username } = useAuth();

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.removeAttribute('data-theme');
    } else {
      root.setAttribute('data-theme', 'light');
    }
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
  }, [isDark]);

  return (
    <Router>
      <div style={{ minHeight: '100dvh' }}>

        {/* ── Floating Island Navbar ── */}
        <div style={{ padding: '0 1rem' }}>
          <header className="app-header">

            {/* Brand */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
              <div className="live-dot" title="System Online" />
              <div className="app-header-brand">
                <h1>Visa Validation Terminal</h1>
                <span className="header-brand-sub">UAE Border Control · AI Compliance System</span>
              </div>
            </div>

            {/* Right side: Nav + Theme toggle */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>

              {isAuthenticated && (
                <nav className="app-nav">
                  <NavLink
                    to="/dashboard"
                    className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                  >
                    Dashboard
                  </NavLink>
                  <NavLink
                    to="/"
                    end
                    className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                  >
                    Queue
                  </NavLink>
                </nav>
              )}

              {/* ── Theme toggle pill ── */}
              <button
                id="theme-toggle"
                onClick={() => setIsDark(p => !p)}
                title={isDark ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.4rem',
                  padding: '0.45rem 0.85rem',
                  borderRadius: '9999px',
                  border: '1px solid var(--glass-border-bright)',
                  background: 'var(--glass-fill)',
                  color: 'var(--color-text-secondary)',
                  cursor: 'pointer',
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  fontFamily: 'var(--font-sans)',
                  transition: 'all 0.3s var(--ease-out)',
                  whiteSpace: 'nowrap',
                  flexShrink: 0,
                }}
                onMouseEnter={e => {
                  (e.currentTarget as HTMLButtonElement).style.color = 'var(--color-text-primary)';
                  (e.currentTarget as HTMLButtonElement).style.background = 'var(--glass-fill-hover)';
                  (e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--glass-border-bright)';
                }}
                onMouseLeave={e => {
                  (e.currentTarget as HTMLButtonElement).style.color = 'var(--color-text-secondary)';
                  (e.currentTarget as HTMLButtonElement).style.background = 'var(--glass-fill)';
                  (e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--glass-border-bright)';
                }}
              >
                {/* Animated icon swap */}
                <span style={{
                  display: 'inline-flex',
                  transition: 'transform 0.4s var(--ease-out), opacity 0.3s',
                  transform: isDark ? 'rotate(0deg)' : 'rotate(180deg)',
                }}>
                  {isDark ? <SunIcon /> : <MoonIcon />}
                </span>
                <span className="hide-mobile">{isDark ? 'Light' : 'Dark'}</span>
              </button>

              {isAuthenticated && (
                <button
                  onClick={logout}
                  title="Logout"
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: '0.45rem 0.85rem',
                    borderRadius: '9999px',
                    border: '1px solid var(--glass-border-bright)',
                    background: 'var(--glass-fill)',
                    color: 'var(--color-red)',
                    cursor: 'pointer',
                    fontSize: '0.72rem',
                    fontWeight: 600,
                    transition: 'all 0.3s var(--ease-out)',
                    flexShrink: 0,
                    gap: '0.3rem'
                  }}
                  onMouseEnter={e => {
                    (e.currentTarget as HTMLButtonElement).style.background = 'rgba(239, 68, 68, 0.1)';
                    (e.currentTarget as HTMLButtonElement).style.borderColor = 'rgba(239, 68, 68, 0.2)';
                  }}
                  onMouseLeave={e => {
                    (e.currentTarget as HTMLButtonElement).style.background = 'var(--glass-fill)';
                    (e.currentTarget as HTMLButtonElement).style.borderColor = 'var(--glass-border-bright)';
                  }}
                >
                  <LogOut size={14} />
                  <span className="hide-mobile">Logout</span>
                </button>
              )}

            </div>
          </header>
        </div>

        {/* ── Page Content ── */}
        <main className="container">
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            
            <Route path="/" element={<ProtectedRoute><Queue /></ProtectedRoute>} />
            <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/review/:jobId" element={<ProtectedRoute><ReviewDetail /></ProtectedRoute>} />
          </Routes>
        </main>

      </div>
    </Router>
  );
}

function App() {
  return (
    <AuthProvider>
      <MainApp />
    </AuthProvider>
  );
}

export default App;
