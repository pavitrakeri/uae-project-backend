import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { API_BASE } from '../config';
import { Lock, User } from 'lucide-react';

export default function Login() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);

    try {
      const response = await fetch(`${API_BASE}/api/v1/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData.toString()
      });

      if (!response.ok) {
        throw new Error('Invalid username or password');
      }

      const data = await response.json();
      login(data.access_token, username);
      navigate('/');
    } catch (err: any) {
      setError(err.message || 'Failed to login');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '75vh', padding: '1rem 0' }}>
      <div className="double-bezel animate-fade-up" style={{ width: 'min(420px, 100%)' }}>
        <div className="double-bezel-inner" style={{ padding: '2.5rem 2rem' }}>
          <div className="eyebrow" style={{ justifyContent: 'center', marginBottom: '0.5rem' }}>Security Portal</div>
          <h2 style={{ textAlign: 'center', marginBottom: '2rem', fontSize: '1.5rem', fontWeight: 700, letterSpacing: '-0.02em' }}>
            Access <span style={{ color: 'var(--color-teal)' }}>Terminal</span>
          </h2>
          
          {error && (
            <div className="animate-fade-up" style={{ background: 'var(--color-red-dim)', color: 'var(--color-red)', padding: '0.75rem 1rem', borderRadius: '0.75rem', marginBottom: '1.25rem', fontSize: '0.825rem', fontWeight: 600, border: '1px solid rgba(239, 68, 68, 0.25)' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            <div>
              <label className="mono" style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.7rem', textTransform: 'uppercase', letterSpacing: '0.12em', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Operator ID</label>
              <div style={{ position: 'relative' }}>
                <User size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)', pointerEvents: 'none' }} />
                <input 
                  type="text" 
                  className="agency-input"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Enter operator ID..."
                  required
                />
              </div>
            </div>
            
            <div>
              <label className="mono" style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.7rem', textTransform: 'uppercase', letterSpacing: '0.12em', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Passcode</label>
              <div style={{ position: 'relative' }}>
                <Lock size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)', pointerEvents: 'none' }} />
                <input 
                  type="password"
                  className="agency-input"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter passcode..."
                  required
                />
              </div>
            </div>

            <button 
              type="submit" 
              disabled={loading}
              className="btn btn-primary"
              style={{ marginTop: '0.5rem', width: '100%', justifyContent: 'center', padding: '0.85rem' }}
            >
              {loading ? (
                <>
                  <div style={{ width: 14, height: 14, borderRadius: '50%', border: '2px solid rgba(3,3,5,0.3)', borderTopColor: '#030305', animation: 'spin 0.8s linear infinite' }} />
                  Authenticating...
                </>
              ) : 'Authenticate'}
            </button>
          </form>

          <div className="divider" />

          <p style={{ textAlign: 'center', fontSize: '0.825rem', color: 'var(--color-text-muted)' }}>
            No security clearance yet? <Link to="/register" style={{ color: 'var(--color-teal)', fontWeight: 600, transition: 'opacity 0.2s' }}>Request Clearance</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
