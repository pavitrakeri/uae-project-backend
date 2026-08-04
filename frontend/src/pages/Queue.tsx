import { useRef, useEffect, useState, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { API_BASE } from '../config';
import { useAuth } from '../context/AuthContext';

interface JobSummary {
  job_id: string;
  filename: string;
  status: string;
  score: number | null;
}

interface BatchResult {
  filename: string;
  job_id: string | null;
  status: string;
  score?: number | null;
  error?: string;
}

// Score color helper
const scoreColor = (score: number | null) => {
  if (score === null) return 'var(--color-text-muted)';
  if (score >= 85) return 'var(--color-green)';
  if (score >= 60) return 'var(--color-amber)';
  return 'var(--color-red)';
};

// Score bar fill color
const barColor = (score: number | null) => {
  if (score === null) return 'var(--glass-border-bright)';
  if (score >= 85) return 'var(--color-green)';
  if (score >= 60) return 'var(--color-amber)';
  return 'var(--color-red)';
};

// Status badge
const StatusBadge = ({ status }: { status: string }) => {
  const map: Record<string, { label: string; cls: string }> = {
    PASSED:    { label: 'Passed',    cls: 'pass'    },
    FAILED:    { label: 'Failed',    cls: 'fail'    },
    VALIDATING:{ label: 'Scanning…', cls: 'pending' },
    UPLOADED:  { label: 'Queued',    cls: 'pending' },
    ERROR:     { label: 'Error',     cls: 'fail'    },
  };
  const { label, cls } = map[status] ?? { label: status, cls: 'flag' };
  return <span className={`status-chip ${cls}`}>{label}</span>;
};

const Queue = () => {
  const [jobs, setJobs]               = useState<JobSummary[]>([]);
  const [loading, setLoading]         = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isDragActive, setIsDragActive] = useState(false);
  const [webhookUrl, setWebhookUrl]     = useState('');
  const [batchResults, setBatchResults] = useState<BatchResult[] | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate     = useNavigate();

  const { token, logout } = useAuth();

  const fetchJobs = useCallback(() => {
    fetch(`${API_BASE}/api/v1/jobs`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
      .then(r => {
        if (r.status === 401) {
          logout();
          throw new Error('Unauthorized');
        }
        if (!r.ok) throw new Error('Failed to fetch jobs');
        return r.json();
      })
      .then(d => { setJobs(Array.isArray(d) ? d : []); setLoading(false); })
      .catch(() => { setJobs([]); setLoading(false); });
  }, [token, logout]);

  useEffect(() => { fetchJobs(); }, [fetchJobs]);

  const processFiles = useCallback(async (files: File[]) => {
    if (files.length === 0) return;
    setUploadError(null);
    setBatchResults(null);

    // Single file — navigate directly to review page
    if (files.length === 1) {
      setIsUploading(true);
      const fd = new FormData();
      fd.append('file', files[0]);
      if (webhookUrl.trim()) fd.append('webhook_url', webhookUrl.trim());
      try {
        const res = await fetch(`${API_BASE}/api/v1/images/upload`, {
          method: 'POST', body: fd,
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          navigate(`/review/${data.job_id}`);
        } else {
          const err = await res.json();
          setUploadError(err.detail || 'Upload failed');
        }
      } catch { setUploadError('Network error — check your connection.'); }
      finally { setIsUploading(false); if (fileInputRef.current) fileInputRef.current.value = ''; }
      return;
    }

    // Multiple files — batch upload
    setIsUploading(true);
    const fd = new FormData();
    files.forEach(f => fd.append('files', f));
    if (webhookUrl.trim()) fd.append('webhook_url', webhookUrl.trim());
    try {
      const res = await fetch(`${API_BASE}/api/v1/images/batch-upload`, {
        method: 'POST', body: fd,
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setBatchResults(data.results);
        fetchJobs();
      } else {
        const err = await res.json();
        setUploadError(err.detail || 'Batch upload failed');
      }
    } catch { setUploadError('Network error — check your connection.'); }
    finally { setIsUploading(false); if (fileInputRef.current) fileInputRef.current.value = ''; }
  }, [webhookUrl, token, navigate, fetchJobs]);

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length > 0) processFiles(files);
  };

  const jobsList = Array.isArray(jobs) ? jobs : [];

  return (
    <div style={{ paddingTop: 0 }}>

      {/* ── Full-screen processing overlay ── */}
      {isUploading && (
        <div style={{
          position: 'fixed', inset: 0, zIndex: 200,
          background: 'rgba(3,3,5,0.85)',
          backdropFilter: 'blur(20px) saturate(140%)',
          WebkitBackdropFilter: 'blur(20px) saturate(140%)',
          display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center', gap: '2rem',
        }}>
          <div className="double-bezel animate-fade-up" style={{ width: 'min(420px, 90vw)' }}>
            <div className="double-bezel-inner" style={{ textAlign: 'center', padding: '3rem 2.5rem' }}>
              {/* Spinning ring */}
              <div style={{
                width: 72, height: 72, borderRadius: '50%',
                border: '2px solid var(--glass-border)',
                borderTopColor: 'var(--color-teal)',
                animation: 'spin 0.9s linear infinite',
                margin: '0 auto 2rem',
              }} />
              <h3 style={{ fontSize: '1.25rem', marginBottom: '0.65rem' }}>
                AI Validation in Progress
              </h3>
              <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.825rem', lineHeight: 1.7 }}>
                Running 9 compliance layers<br />and GPT-4o vision analysis…
              </p>
            </div>
          </div>
          <p className="mono animate-fade-up delay-200" style={{ fontSize: '0.65rem', color: 'var(--color-text-muted)', letterSpacing: '0.15em', textTransform: 'uppercase' }}>
            Do not close this window
          </p>
        </div>
      )}

      {/* ── Page header ── */}
      <div className="animate-fade-up" style={{ marginBottom: '2.5rem' }}>
        <div className="eyebrow">Submission Queue</div>
        <h2 style={{ fontSize: 'clamp(2rem, 4vw, 3rem)', letterSpacing: '-0.03em', lineHeight: 1 }}>
          Document<br />
          <span style={{ color: 'var(--color-teal)' }}>Intake Terminal</span>
        </h2>
        <p style={{ marginTop: '0.85rem', color: 'var(--color-text-secondary)', fontSize: '0.875rem', maxWidth: '440px', lineHeight: 1.7 }}>
          Upload a UAE visa photo for instant AI compliance analysis across 9 strict verification layers.
        </p>
      </div>

      {/* ── Magnetic Dropzone ── */}
      <div
        className={`double-bezel magnetic-dropzone animate-fade-up delay-100${isDragActive ? ' is-drag-active' : ''}`}
        style={{ marginBottom: '2.5rem', borderRadius: '1.5rem' }}
        onClick={() => fileInputRef.current?.click()}
        onDragOver={e => { e.preventDefault(); setIsDragActive(true); }}
        onDragLeave={e => { e.preventDefault(); setIsDragActive(false); }}
        onDrop={e => { e.preventDefault(); setIsDragActive(false); const files = Array.from(e.dataTransfer.files); if (files.length > 0) processFiles(files); }}
      >
        <div className="double-bezel-inner magnetic-dropzone-inner"
          style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '4rem 2rem', textAlign: 'center', gap: '1.25rem' }}
        >
          {/* Icon ring */}
          <div style={{
            width: 72, height: 72, borderRadius: '50%',
            border: `1.5px solid ${isDragActive ? 'var(--color-teal)' : 'var(--glass-border-bright)'}`,
            background: isDragActive ? 'var(--color-teal-glow)' : 'var(--glass-fill)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            transition: 'all 0.35s var(--ease-out)',
            boxShadow: isDragActive ? '0 0 30px -5px var(--color-teal-glow)' : 'none',
          }}>
            {/* Upload arrow SVG — ultra-light line style */}
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none"
              stroke={isDragActive ? 'var(--color-teal)' : 'var(--color-text-secondary)'}
              strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"
              style={{ transition: 'all 0.35s var(--ease-out)', transform: isDragActive ? 'translateY(-2px)' : 'none' }}
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
          </div>

          <div>
            <h3 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: '0.4rem', color: isDragActive ? 'var(--color-teal)' : 'var(--color-text-primary)', transition: 'color 0.3s' }}>
              {isDragActive ? 'Release to analyse' : 'Drop photos here or click to browse'}
            </h3>
            <p style={{ color: 'var(--color-text-muted)', fontSize: '0.8rem', lineHeight: 1.6 }}>
              JPG · PNG · Single or multiple files (up to 10)
            </p>
          </div>

          {uploadError && (
            <div style={{
              padding: '0.6rem 1.25rem',
              background: 'var(--color-red-dim)',
              border: '1px solid rgba(239,68,68,0.2)',
              borderRadius: '9999px',
              color: 'var(--color-red)',
              fontSize: '0.75rem', fontWeight: 600,
            }}>
              {uploadError}
            </div>
          )}
        </div>
      </div>

      {/* ── Webhook Input ── */}
      <div className="animate-fade-up delay-150" style={{ marginBottom: '2.5rem', display: 'flex', justifyContent: 'center' }}>
        <div style={{ width: '100%', maxWidth: '440px' }}>
          <label className="mono" style={{ display: 'block', fontSize: '0.65rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.15em', marginBottom: '0.6rem', paddingLeft: '0.5rem' }}>
            Webhook URL (Optional)
          </label>
          <div style={{
            position: 'relative',
            background: 'var(--glass-fill)',
            border: '1px solid var(--glass-border)',
            borderRadius: '1rem',
            overflow: 'hidden',
            transition: 'border-color 0.3s'
          }}>
            <input
              type="url"
              placeholder="https://webhook.site/..."
              value={webhookUrl}
              onChange={e => setWebhookUrl(e.target.value)}
              style={{
                width: '100%',
                background: 'transparent',
                border: 'none',
                color: 'var(--color-text-primary)',
                padding: '0.9rem 1.25rem',
                fontSize: '0.85rem',
                outline: 'none',
                fontFamily: 'var(--font-mono)'
              }}
            />
          </div>
          <p style={{ marginTop: '0.5rem', fontSize: '0.7rem', color: 'var(--color-text-secondary)', paddingLeft: '0.5rem' }}>
            We will POST the JSON extraction results here when finished.
          </p>
        </div>
      </div>

      <input ref={fileInputRef} type="file" accept=".jpg,.jpeg,.png" multiple style={{ display: 'none' }} onChange={onFileChange} />

      {/* ── Batch Results Summary ── */}
      {batchResults && (
        <div className="double-bezel animate-fade-up" style={{ marginBottom: '2.5rem' }}>
          <div className="double-bezel-inner" style={{ padding: '1.5rem 2rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
              <div>
                <div className="mono" style={{ fontSize: '0.6rem', color: 'var(--color-teal)', textTransform: 'uppercase', letterSpacing: '0.15em', marginBottom: '0.35rem' }}>Batch Complete</div>
                <h3 style={{ fontSize: '1.1rem' }}>Results — {batchResults.length} files processed</h3>
              </div>
              <button onClick={() => setBatchResults(null)} className="btn btn-ghost" style={{ fontSize: '0.72rem', padding: '0.4rem 1rem' }}>Dismiss</button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.65rem' }}>
              {batchResults.map((r, i) => (
                <div key={i} style={{ display: 'grid', gridTemplateColumns: '1fr auto auto', gap: '1rem', alignItems: 'center', padding: '0.75rem 1rem', borderRadius: '0.65rem', background: 'var(--glass-fill)', border: '1px solid var(--glass-border)' }}>
                  <span style={{ fontSize: '0.85rem', fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.filename}</span>
                  {r.score != null && (
                    <span className="mono" style={{ fontSize: '0.9rem', fontWeight: 700, color: r.score >= 85 ? 'var(--color-green)' : r.score >= 60 ? 'var(--color-amber)' : 'var(--color-red)' }}>
                      {r.score.toFixed(1)}
                    </span>
                  )}
                  {r.job_id
                    ? <Link to={`/review/${r.job_id}`} className="btn btn-ghost" style={{ padding: '0.3rem 0.8rem', fontSize: '0.7rem', whiteSpace: 'nowrap' }}>Review →</Link>
                    : <span className="mono" style={{ fontSize: '0.7rem', color: 'var(--color-red)' }}>{r.error || 'Error'}</span>
                  }
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── Job list ── */}
      <div className="double-bezel animate-fade-up delay-150">
        <div className="double-bezel-inner" style={{ padding: 0, overflow: 'hidden' }}>
          <div className="queue-table-container">
            <div className="queue-table-inner">
              {/* Table header */}
              <div style={{
                display: 'grid',
                gridTemplateColumns: '140px 1fr 110px 120px 90px',
                gap: '1rem',
                padding: '1rem 1.5rem',
                borderBottom: '1px solid var(--glass-border)',
                background: 'var(--glass-fill)',
              }}>
                {['Job ID', 'Filename', 'Score', 'Status', ''].map(h => (
                  <span key={h} className="mono" style={{
                    fontSize: '0.6rem', fontWeight: 600, textTransform: 'uppercase',
                    letterSpacing: '0.15em', color: 'var(--color-text-muted)',
                  }}>{h}</span>
                ))}
              </div>

              {/* Rows */}
              {loading ? (
                <div style={{ padding: '4rem', textAlign: 'center', color: 'var(--color-text-muted)', fontSize: '0.875rem' }}>
                  <div style={{ width: 28, height: 28, borderRadius: '50%', border: '2px solid var(--glass-border)', borderTopColor: 'var(--color-teal)', animation: 'spin 0.9s linear infinite', margin: '0 auto 1rem' }} />
                  Loading queue…
                </div>
              ) : jobsList.length === 0 ? (
                <div style={{ padding: '5rem 2rem', textAlign: 'center' }}>
                  <div style={{
                    width: 56, height: 56, borderRadius: '50%',
                    border: '1px solid var(--glass-border)',
                    background: 'var(--glass-fill)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    margin: '0 auto 1.5rem',
                  }}>
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--color-text-muted)" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
                    </svg>
                  </div>
                  <h3 style={{ fontSize: '1.1rem', marginBottom: '0.4rem', color: 'var(--color-text-primary)' }}>Queue is empty</h3>
                  <p style={{ color: 'var(--color-text-muted)', fontSize: '0.825rem' }}>Upload a photo above to begin analysis.</p>
                </div>
              ) : (
                jobsList.map((job, i) => (
                  <div
                    key={job.job_id}
                    className={`table-row-haptic animate-fade-up delay-${Math.min(100 + i * 50, 600)}`}
                    style={{
                      display: 'grid',
                      gridTemplateColumns: '140px 1fr 110px 120px 90px',
                      gap: '1rem',
                      padding: '1.1rem 1.5rem',
                      borderBottom: '1px solid var(--glass-border)',
                      alignItems: 'center',
                    }}
                  >
                    {/* Job ID */}
                    <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
                      {job.job_id.split('-')[0]}…
                    </span>

                    {/* Filename */}
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.875rem', marginBottom: '0.35rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '100%' }}>
                        {job.filename}
                      </div>
                      {/* Score bar */}
                      <div className="score-bar-track" style={{ width: '100%', maxWidth: 180 }}>
                        <div className="score-bar-fill" style={{
                          width: job.score !== null ? `${job.score}%` : '0%',
                          background: barColor(job.score),
                          opacity: job.score !== null ? 1 : 0.3,
                        }} />
                      </div>
                    </div>

                    {/* Score */}
                    <span className="mono" style={{ fontSize: '1.1rem', fontWeight: 700, color: scoreColor(job.score) }}>
                      {job.score !== null ? job.score.toFixed(1) : '—'}
                    </span>

                    {/* Status */}
                    <StatusBadge status={job.status} />

                    {/* Action */}
                    <div className="action-cell" style={{ display: 'flex', justifyContent: 'flex-end' }}>
                      <Link
                        to={`/review/${job.job_id}`}
                        className="btn btn-ghost"
                        style={{ padding: '0.45rem 1rem', fontSize: '0.75rem' }}
                      >
                        Review
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>
                        </svg>
                      </Link>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ── Footer stat line ── */}
      {jobsList.length > 0 && (
        <div className="animate-fade-up delay-200" style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', justifyContent: 'space-between', alignItems: 'center', padding: '1.25rem 0 0', color: 'var(--color-text-muted)' }}>
          <span className="mono" style={{ fontSize: '0.7rem', letterSpacing: '0.1em' }}>
            {jobsList.length} RECORD{jobsList.length !== 1 ? 'S' : ''} IN QUEUE
          </span>
          <span className="mono" style={{ fontSize: '0.7rem', letterSpacing: '0.1em' }}>
            {jobsList.filter(j => j.status === 'PASSED').length} PASSED ·{' '}
            {jobsList.filter(j => j.status === 'FAILED').length} FAILED
          </span>
        </div>
      )}
    </div>
  );
};

export default Queue;
