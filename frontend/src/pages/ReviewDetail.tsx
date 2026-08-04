import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { API_BASE } from '../config';
import { useAuth } from '../context/AuthContext';

interface CheckResult {
  check_name: string;
  passed: boolean;
  score: number;
  fixable: boolean;
  message: string;
  details: any;
}

interface JobReport {
  job_id: string;
  original_filename: string;
  status: string;
  compliance_score: number | null;
  validation_results: CheckResult[] | null;
  issues_detected: string[] | null;
  created_at: string;
  completed_at: string | null;
  file_path: string | null;
  corrected_file_path: string | null;
  auto_corrected: boolean;
  can_be_corrected: boolean;
  extracted_data?: Record<string, any> | null;
}

/* Friendly check names */
const CHECK_LABELS: Record<string, string> = {
  ai_vision_check:      'AI Vision',
  format_check:         'Format',
  resolution_check:     'Resolution',
  blur_check:           'Sharpness',
  face_check:           'Face Detection',
  face_mesh_check:      'Facial Analysis',
  glasses_check:        'Eyewear',
  background_check:     'Background',
  brightness_check:     'Exposure',
  ocr_readability_check:'OCR Readability',
};

/* Check row icon */
const CheckIcon = ({ passed, fixable }: { passed: boolean; fixable: boolean }) => {
  if (passed) {
    return (
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="var(--color-green)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="20 6 9 17 4 12"/>
      </svg>
    );
  }
  if (fixable) {
    return (
      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="var(--color-amber)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
        <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
        <line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
      </svg>
    );
  }
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="var(--color-red)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
    </svg>
  );
};

/* Score ring SVG */
const ScoreRing = ({ score }: { score: number }) => {
  const r = 54;
  const circ = 2 * Math.PI * r;
  const fill = (score / 100) * circ;
  const color = score >= 85 ? 'var(--color-green)' : score >= 60 ? 'var(--color-amber)' : 'var(--color-red)';
  const textColor = color;

  return (
    <div style={{ position: 'relative', width: 140, height: 140, flexShrink: 0 }}>
      <svg width="140" height="140" style={{ transform: 'rotate(-90deg)' }}>
        <circle cx="70" cy="70" r={r} fill="none" stroke="var(--glass-fill-hover)" strokeWidth="6" />
        <circle
          cx="70" cy="70" r={r} fill="none"
          stroke={color} strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={`${fill} ${circ}`}
          style={{ transition: 'stroke-dasharray 1.4s var(--ease-spring)', filter: `drop-shadow(0 0 6px ${color})` }}
        />
      </svg>
      <div style={{
        position: 'absolute', inset: 0,
        display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
      }}>
        <span className="mono" style={{ fontSize: '1.9rem', fontWeight: 800, letterSpacing: '-0.04em', lineHeight: 1, color: textColor }}>
          {score.toFixed(0)}
        </span>
        <span style={{ fontSize: '0.55rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.12em', marginTop: '2px' }}>
          Score
        </span>
      </div>
    </div>
  );
};

const ReviewDetail = () => {
  const { jobId } = useParams<{ jobId: string }>();
  const [job, setJob] = useState<JobReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [correcting, setCorrecting] = useState(false);
  const [correctionError, setCorrectionError] = useState<string | null>(null);
  const [verdict, setVerdict] = useState<'APPROVED' | 'REJECTED' | null>(null);
  const [rejecting, setRejecting] = useState(false);

  const { token, logout } = useAuth();

  useEffect(() => {
    const fetchJob = () => {
      fetch(`${API_BASE}/api/v1/jobs/${jobId}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
        .then(r => {
          if (r.status === 401) {
            logout();
            throw new Error('Unauthorized');
          }
          if (!r.ok) throw new Error('Failed to fetch job');
          return r.json();
        })
        .then(d => { setJob(d); setLoading(false); })
        .catch(() => setLoading(false));
    };
    fetchJob();
  }, [jobId, token, logout]);

  const handleCorrect = async () => {
    if (!job) return;
    setCorrecting(true);
    setCorrectionError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/jobs/${job.job_id}/correct`, { 
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail || 'Correction failed'); }
      const updated = await res.json();
      setJob(updated);
    } catch (e: unknown) {
      if (e instanceof Error) {
        setCorrectionError(e.message || 'An error occurred.');
      } else {
        setCorrectionError('An error occurred.');
      }
    } finally {
      setCorrecting(false);
    }
  };

  const handleReject = async () => {
    if (!job) return;
    setRejecting(true);
    try {
      const res = await fetch(`${API_BASE}/api/v1/jobs/${job.job_id}/reject`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      if (res.ok) {
        const updated = await res.json();
        setJob(updated);
        setVerdict('REJECTED');
      }
    } catch {
      // Failed to reject
    } finally {
      setRejecting(false);
    }
  };

  const getImageUrl = (path: string | null) => {
    if (!path) return null;
    if (path.startsWith('http')) return path;
    const filename = path.replace(/\\/g, '/').split('/').pop();
    return `${API_BASE}/uploads/${filename}`;
  };

  const handleDownload = async (url: string, filename: string) => {
    try {
      const blob = await fetch(url).then(r => r.blob());
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch {}
  };

  /* ── Loading ── */
  if (loading) return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '50vh', gap: '1.5rem' }}>
      <div style={{ width: 40, height: 40, borderRadius: '50%', border: '2px solid var(--glass-border)', borderTopColor: 'var(--color-teal)', animation: 'spin 0.9s linear infinite' }} />
      <p className="mono" style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', letterSpacing: '0.15em', textTransform: 'uppercase' }}>
        Loading review…
      </p>
    </div>
  );

  if (!job) return (
    <div style={{ textAlign: 'center', padding: '6rem 2rem', color: 'var(--color-text-muted)' }}>
      <p>Job not found.</p>
    </div>
  );

  const originalUrl  = getImageUrl(job.file_path);
  const correctedUrl = getImageUrl(job.corrected_file_path);
  const downloadUrl  = correctedUrl || originalUrl;
  const downloadName = job.auto_corrected
    ? `corrected_${job.original_filename.replace(/\.[^.]+$/, '')}.jpg`
    : `approved_${job.original_filename}`;

  const hasFatalErrors = job.validation_results?.some(r => !r.passed && !r.fixable);

  return (
    <div style={{ paddingTop: 0 }}>

      {/* ── Back + Job ID bar ── */}
      <div className="animate-fade-up" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '2.5rem' }}>
        <Link to="/" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.6rem', color: 'var(--color-text-secondary)', fontSize: '0.825rem', fontWeight: 600, transition: 'color 0.25s' }}
          onMouseEnter={e => (e.currentTarget.style.color = 'var(--color-text-primary)')}
          onMouseLeave={e => (e.currentTarget.style.color = 'var(--color-text-secondary)')}
        >
          <div style={{ width: 30, height: 30, borderRadius: '50%', background: 'var(--glass-fill)', border: '1px solid var(--glass-border)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>
            </svg>
          </div>
          Back to Queue
        </Link>
        <div style={{ textAlign: 'right' }}>
          <div className="mono" style={{ fontSize: '0.6rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.15em', marginBottom: '2px' }}>Job ID</div>
          <div className="mono" style={{ fontSize: '0.8rem', color: 'var(--color-text-secondary)' }}>{job.job_id}</div>
        </div>
      </div>

      {/* ── STATUS BANNERS ── */}

      {/* Correction consent */}
      {job.can_be_corrected && !job.auto_corrected && (
        <div className="animate-fade-up" style={{
          marginBottom: '1.5rem', padding: '1.25rem 1.5rem', borderRadius: '1rem',
          background: 'rgba(245,158,11,0.06)', border: '1px solid rgba(245,158,11,0.2)',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1.5rem', flexWrap: 'wrap',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <div style={{ width: 38, height: 38, borderRadius: '50%', background: 'rgba(245,158,11,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--color-amber)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>
              </svg>
            </div>
            <div>
              <div style={{ fontWeight: 700, color: 'var(--color-amber)', fontSize: '0.875rem', marginBottom: '0.2rem' }}>Fixable Issues Detected</div>
              <div style={{ color: 'var(--color-text-secondary)', fontSize: '0.775rem' }}>
                Our AI can automatically correct the background, crop, and brightness. Allow it to proceed?
              </div>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexShrink: 0 }}>
            {correctionError && <span style={{ fontSize: '0.7rem', color: 'var(--color-red)' }}>{correctionError}</span>}
            <button onClick={handleCorrect} disabled={correcting} className="btn btn-primary" style={{ minWidth: 130, fontSize: '0.8rem' }}>
              {correcting ? (
                <>
                  <div style={{ width: 14, height: 14, borderRadius: '50%', border: '2px solid rgba(3,3,5,0.3)', borderTopColor: '#030305', animation: 'spin 0.8s linear infinite' }} />
                  Fixing…
                </>
              ) : (
                <>
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>
                  </svg>
                  Yes, Fix It
                </>
              )}
            </button>
          </div>
        </div>
      )}

      {/* Fatal error — pre-correction */}
      {hasFatalErrors && !job.auto_corrected && (
        <div className="animate-fade-up" style={{
          marginBottom: '1.5rem', padding: '1.25rem 1.5rem', borderRadius: '1rem',
          background: 'var(--color-red-dim)', border: '1px solid rgba(239,68,68,0.2)',
          display: 'flex', alignItems: 'center', gap: '1rem',
        }}>
          <div style={{ width: 38, height: 38, borderRadius: '50%', background: 'rgba(239,68,68,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--color-red)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
          </div>
          <div>
            <div style={{ fontWeight: 700, color: 'var(--color-red)', fontSize: '0.875rem', marginBottom: '0.2rem' }}>This image cannot be auto-corrected</div>
            <div style={{ color: 'var(--color-text-secondary)', fontSize: '0.775rem' }}>One or more critical issues require the applicant to retake the photo.</div>
          </div>
        </div>
      )}

      {/* Fatal error — post-correction */}
      {job.status === 'FAILED' && job.auto_corrected && (
        <div className="animate-fade-up" style={{
          marginBottom: '1.5rem', padding: '1.25rem 1.5rem', borderRadius: '1rem',
          background: 'var(--color-red-dim)', border: '1px solid rgba(239,68,68,0.2)',
          display: 'flex', alignItems: 'center', gap: '1rem',
        }}>
          <div style={{ width: 38, height: 38, borderRadius: '50%', background: 'rgba(239,68,68,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--color-amber)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
              <line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>
          </div>
          <div>
            <div style={{ fontWeight: 700, color: 'var(--color-red)', fontSize: '0.875rem', marginBottom: '0.2rem' }}>Auto-Correction Failed to Reach Compliance</div>
            <div style={{ color: 'var(--color-text-secondary)', fontSize: '0.775rem' }}>
              The AI attempted to fix this image but the result still fails our strict standards. Reject this entry and request a new photo.
            </div>
          </div>
        </div>
      )}

      {/* ── Main split layout ── */}
      <div className="split-grid">

        {/* ════ LEFT — Image Panel ════ */}
        <div className="double-bezel animate-fade-up delay-100">
          <div className="double-bezel-inner" style={{ padding: '2rem' }}>
            <div className="eyebrow">Visual Analysis</div>
            <h2 style={{ fontSize: '1.35rem', marginBottom: '1.75rem', lineHeight: 1.2, wordBreak: 'break-all' }}>
              {job.original_filename}
            </h2>

            {/* Images */}
            <div className={`review-images-grid${job.auto_corrected && correctedUrl ? '' : ' single'}`}>
              {/* Original */}
              <div>
                <p className="mono" style={{ fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.12em', color: 'var(--color-text-muted)', marginBottom: '0.75rem', fontWeight: 600 }}>
                  Original
                </p>
                <div style={{ borderRadius: '0.75rem', overflow: 'hidden', border: '1px solid var(--glass-border)', background: 'var(--color-bg-void)' }}>
                  {originalUrl
                    ? <img src={originalUrl} alt="Original" style={{ width: '100%', display: 'block', objectFit: 'contain', maxHeight: 380 }} />
                    : <div style={{ height: 240, background: 'var(--glass-fill)' }} />}
                </div>
              </div>

              {/* Corrected */}
              {job.auto_corrected && correctedUrl && (
                <div>
                  <p className="mono" style={{ fontSize: '0.6rem', textTransform: 'uppercase', letterSpacing: '0.12em', color: 'var(--color-teal)', marginBottom: '0.75rem', fontWeight: 700 }}>
                    AI Corrected ✦
                  </p>
                  <div style={{ borderRadius: '0.75rem', overflow: 'hidden', border: '1.5px solid var(--color-teal)', background: 'var(--color-bg-void)', boxShadow: '0 0 24px -8px var(--color-teal-glow)' }}>
                    <img src={correctedUrl} alt="Corrected" style={{ width: '100%', display: 'block', objectFit: 'contain', maxHeight: 380 }} />
                  </div>
                </div>
              )}
            </div>

            {/* Download */}
            {downloadUrl && (
              <button
                onClick={() => handleDownload(downloadUrl, downloadName)}
                className="btn btn-ghost"
                style={{ width: '100%', justifyContent: 'center', gap: '0.65rem' }}
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                  <polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>
                </svg>
                Download {job.auto_corrected ? 'AI-Corrected' : 'Original'} Image
              </button>
            )}
          </div>
        </div>

        {/* ════ RIGHT — Compliance + Verdict ════ */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>

          {/* Compliance Matrix */}
          <div className="double-bezel animate-fade-up delay-150">
            <div className="double-bezel-inner" style={{ padding: '1.75rem' }}>

              {/* Header */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem', paddingBottom: '1.25rem', borderBottom: '1px solid var(--glass-border)' }}>
                <div>
                  <div className="eyebrow" style={{ marginBottom: '0.5rem' }}>Telemetry</div>
                  <h3 style={{ fontSize: '1.15rem' }}>Compliance Matrix</h3>
                </div>
                {job.compliance_score !== null && (
                  <ScoreRing score={job.compliance_score} />
                )}
              </div>

              {/* Check rows */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>
                {(Array.isArray(job.validation_results) ? job.validation_results : []).map((res, i) => (
                  <div key={i} style={{ display: 'grid', gridTemplateColumns: '28px 1fr auto', gap: '0.75rem', alignItems: 'flex-start' }}>

                    {/* Status icon */}
                    <div style={{
                      width: 26, height: 26, borderRadius: '50%', flexShrink: 0, marginTop: 1,
                      background: res.passed
                        ? 'rgba(34,197,94,0.1)'
                        : res.fixable ? 'var(--color-amber-dim)' : 'var(--color-red-dim)',
                      border: `1px solid ${res.passed ? 'rgba(34,197,94,0.2)' : res.fixable ? 'rgba(245,158,11,0.2)' : 'rgba(239,68,68,0.2)'}`,
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                    }}>
                      <CheckIcon passed={res.passed} fixable={res.fixable} />
                    </div>

                    {/* Label + message */}
                    <div style={{ minWidth: 0 }}>
                      <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--color-text-primary)', marginBottom: '0.2rem' }}>
                        {CHECK_LABELS[res.check_name] || res.check_name.replace(/_check$/, '').replace(/_/g, ' ')}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--color-text-muted)', lineHeight: 1.5 }}>
                        {res.message}
                      </div>
                    </div>

                    {/* Score */}
                    <span className="mono" style={{
                      fontSize: '0.9rem', fontWeight: 700, flexShrink: 0,
                      color: res.passed ? 'var(--color-text-secondary)' : res.fixable ? 'var(--color-amber)' : 'var(--color-red)',
                    }}>
                      {res.score.toFixed(0)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Extracted Data */}
          {job.extracted_data && job.extracted_data.mrz_found && (
            <div className="double-bezel animate-fade-up delay-175">
              <div className="double-bezel-inner" style={{ padding: '1.75rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
                  <div>
                    <div className="eyebrow" style={{ marginBottom: '0.5rem', color: 'var(--color-teal)' }}>OCR Parsing</div>
                    <h3 style={{ fontSize: '1.15rem' }}>Extracted Data</h3>
                  </div>
                  <div style={{ padding: '0.35rem 0.6rem', background: 'rgba(45,212,191,0.1)', borderRadius: '0.5rem', border: '1px solid rgba(45,212,191,0.2)' }}>
                    <span className="mono" style={{ fontSize: '0.65rem', color: 'var(--color-teal)', fontWeight: 600 }}>
                      {job.extracted_data.method === 'openai' ? 'GPT-4o Vision' : 'EasyOCR'}
                    </span>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                  {[
                    { label: 'Name', value: job.extracted_data.name },
                    job.extracted_data.arabic_name ? { label: 'Arabic Name', value: job.extracted_data.arabic_name } : null,
                    { label: 'Passport No.', value: job.extracted_data.passport_number },
                    { label: 'Nationality', value: job.extracted_data.nationality },
                    { label: 'Date of Birth', value: job.extracted_data.dob },
                  ].filter((f): f is {label: string, value: any} => f !== null).map((field, i) => (
                    <div key={i} style={{ background: 'var(--glass-fill)', padding: '0.85rem 1rem', borderRadius: '0.75rem', border: '1px solid var(--glass-border)' }}>
                      <div className="mono" style={{ fontSize: '0.6rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.4rem' }}>
                        {field.label}
                      </div>
                      <div style={{ fontSize: '0.95rem', fontWeight: 600, color: field.value ? 'var(--color-text-primary)' : 'var(--color-text-muted)' }}>
                        {field.value || 'Not found'}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Final Authorization */}
          <div className="double-bezel animate-fade-up delay-200">
            <div className="double-bezel-inner" style={{ padding: '1.75rem', textAlign: 'center' }}>
              <div className="eyebrow" style={{ justifyContent: 'center' }}>Authorization</div>
              <h3 style={{ fontSize: '1.1rem', marginBottom: '1.5rem' }}>Final Decision</h3>

              {!verdict ? (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
                  <button
                    onClick={handleReject}
                    disabled={rejecting}
                    className="btn btn-danger"
                    style={{ justifyContent: 'center', gap: '0.5rem' }}
                  >
                    {rejecting ? (
                      <div style={{ width: 14, height: 14, borderRadius: '50%', border: '2px solid rgba(255,255,255,0.3)', borderTopColor: '#fff', animation: 'spin 0.8s linear infinite' }} />
                    ) : (
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
                      </svg>
                    )}
                    {rejecting ? 'Rejecting...' : 'Reject'}
                  </button>
                  <button
                    onClick={() => setVerdict('APPROVED')}
                    className="btn btn-primary"
                    style={{ justifyContent: 'center', gap: '0.5rem' }}
                  >
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                    </svg>
                    Approve
                    <div className="btn-icon-wrapper">
                      <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="20 6 9 17 4 12"/>
                      </svg>
                    </div>
                  </button>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.25rem' }}>
                  {/* Stamp */}
                  <div style={{
                    padding: '1rem 2.5rem',
                    border: `2px dashed ${verdict === 'APPROVED' ? 'var(--color-green)' : 'var(--color-red)'}`,
                    borderRadius: '0.75rem',
                    background: verdict === 'APPROVED' ? 'rgba(34,197,94,0.05)' : 'rgba(239,68,68,0.05)',
                    color: verdict === 'APPROVED' ? 'var(--color-green)' : 'var(--color-red)',
                    fontFamily: 'var(--font-mono)',
                    fontWeight: 800,
                    fontSize: '1.5rem',
                    letterSpacing: '0.1em',
                    transform: 'rotate(-2deg)',
                    width: '100%',
                    textAlign: 'center',
                    boxShadow: verdict === 'APPROVED'
                      ? '0 0 30px -10px rgba(34,197,94,0.3)'
                      : '0 0 30px -10px rgba(239,68,68,0.3)',
                  }}>
                    {verdict}
                  </div>

                  {verdict === 'APPROVED' && downloadUrl && (
                    <button
                      onClick={() => handleDownload(downloadUrl, downloadName)}
                      className="btn btn-primary"
                      style={{ width: '100%', justifyContent: 'center' }}
                    >
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                        <polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>
                      </svg>
                      Download {job.auto_corrected ? 'AI-Corrected' : 'Approved'} Image
                      <div className="btn-icon-wrapper">
                        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                          <polyline points="20 6 9 17 4 12"/>
                        </svg>
                      </div>
                    </button>
                  )}

                  <p style={{ fontSize: '0.72rem', color: 'var(--color-text-muted)', lineHeight: 1.6 }}>
                    {job.auto_corrected
                      ? 'AI-enhanced version is ready for visa submission.'
                      : verdict === 'APPROVED'
                        ? 'This image is compliance-ready for visa submission.'
                        : 'Please inform the applicant and request a new photo.'}
                  </p>

                  <button onClick={() => setVerdict(null)} className="btn btn-ghost" style={{ fontSize: '0.75rem', padding: '0.5rem 1.25rem' }}>
                    ← Change Decision
                  </button>
                </div>
              )}
            </div>
          </div>

        </div>{/* end right */}
      </div>{/* end grid */}
    </div>
  );
};

export default ReviewDetail;
