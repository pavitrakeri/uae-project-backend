import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import Queue from './pages/Queue';
import ReviewDetail from './pages/ReviewDetail';
import Dashboard from './pages/Dashboard';

function App() {
  return (
    <Router>
      <div className="app-container">
        <header className="app-header">
          <div>
            <h1>VISA VALIDATION TERMINAL</h1>
            <span className="app-header-brand">UAE BORDER CONTROL SYS</span>
          </div>
          <nav style={{ display: 'flex', gap: '1rem' }}>
            <Link to="/dashboard" className="btn btn-outline" style={{ color: 'var(--color-text-muted)', borderColor: 'var(--color-border)', borderRadius: '9999px', fontSize: '0.75rem', padding: '0.5rem 1rem' }}>
              Dashboard
            </Link>
            <Link to="/" className="btn btn-outline" style={{ color: 'var(--color-ink-navy)', borderColor: 'var(--color-ink-navy)', borderRadius: '9999px', fontSize: '0.75rem', padding: '0.5rem 1rem' }}>
              Queue
            </Link>
          </nav>
        </header>
        
        <main className="container">
          <Routes>
            <Route path="/" element={<Queue />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/review/:jobId" element={<ReviewDetail />} />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
