import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, Check, X, AlertTriangle, ShieldCheck, Download } from 'lucide-react';
import { API_BASE } from '../config';

interface CheckResult {
  check_name: string;
  passed: boolean;
  score: number;
  fixable: boolean;
  message: string;
  details: any;
}

interface JobReport {
  job_id: string; // Fixed from id to job_id
  original_filename: string;
  status: string;
  compliance_score: number | null;
  validation_results: CheckResult[] | null;
  issues_detected: string[] | null;
  created_at: string;
  completed_at: string | null;
  file_path: string | null; // Added
  corrected_file_path: string | null;
  auto_corrected: boolean;
}

const ReviewDetail = () => {
  const { jobId } = useParams<{ jobId: string }>();
  const [job, setJob] = useState<JobReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [finalVerdict, setFinalVerdict] = useState<'APPROVED' | 'REJECTED' | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/api/v1/jobs/${jobId}`)
      .then(res => res.json())
      .then(data => {
        setJob(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error fetching job details", err);
        setLoading(false);
      });
  }, [jobId]);

  if (loading) {
    return (
      <div className="container animate-fade-up">
        <div className="double-bezel" style={{ maxWidth: '400px', margin: '0 auto' }}>
          <div className="double-bezel-inner" style={{ textAlign: 'center', color: 'var(--color-text-muted)' }}>
            Loading review details...
          </div>
        </div>
      </div>
    );
  }

  if (!job) {
    return (
      <div className="container animate-fade-up">
        <div className="double-bezel" style={{ maxWidth: '400px', margin: '0 auto' }}>
          <div className="double-bezel-inner" style={{ textAlign: 'center', color: 'var(--color-fail-crimson)' }}>
            Job not found.
          </div>
        </div>
      </div>
    );
  }

  // Helper to get the public URL for an image path
  const getImageUrl = (path: string | null) => {
    if (!path) return null;
    const filename = path.replace(/\\/g, '/').split('/').pop();
    return `${API_BASE}/uploads/${filename}`;
  };

  const originalUrl = getImageUrl(job.file_path || `uploads/${job.job_id}.jpg`);
  const correctedUrl = getImageUrl(job.corrected_file_path);

  // Best image to download: corrected version if available, otherwise the original
  const downloadUrl = correctedUrl || originalUrl;
  const downloadFilename = job.auto_corrected
    ? `approved_corrected_${job.original_filename.replace(/\.[^.]+$/, '')}.jpg`
    : `approved_${job.original_filename}`;

  const handleDownload = async () => {
    if (!downloadUrl) return;
    try {
      const response = await fetch(downloadUrl);
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = objectUrl;
      link.download = downloadFilename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(objectUrl);
    } catch (err) {
      console.error('Download failed', err);
    }
  };

  const getCheckIcon = (passed: boolean, fixable: boolean) => {
    if (passed) return <Check size={16} color="var(--color-pass-green)" strokeWidth={3} />;
    if (fixable) return <AlertTriangle size={16} color="var(--color-flag-amber)" strokeWidth={3} />;
    return <X size={16} color="var(--color-fail-crimson)" strokeWidth={3} />;
  };

  return (
    <div className="container" style={{ padding: '2rem 1rem' }}>
      
      {/* Top Nav Area */}
      <div className="animate-fade-up" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '3rem' }}>
        <Link to="/" style={{ display: 'flex', alignItems: 'center', color: 'var(--color-ink-navy)', fontWeight: 600, fontSize: '0.875rem' }}>
          <div style={{ width: '32px', height: '32px', borderRadius: '50%', backgroundColor: 'var(--color-border-soft)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginRight: '0.75rem', transition: 'all 0.3s ease' }}>
            <ArrowLeft size={16} />
          </div>
          Queue
        </Link>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.1em' }}>Job ID</div>
          <div className="mono" style={{ fontSize: '0.875rem', fontWeight: 500 }}>{job.job_id}</div>
        </div>
      </div>

      {/* Editorial Split Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '3rem', alignItems: 'start' }}>
        
        {/* Left Column: Image Review (Double Bezel) */}
        <div className="double-bezel animate-fade-up" style={{ animationDelay: '100ms' }}>
          <div className="double-bezel-inner" style={{ padding: '3rem' }}>
            <div className="eyebrow">Visual Analysis</div>
            <h2 style={{ fontSize: '2rem', marginBottom: '2rem' }}>{job.original_filename}</h2>
            
            <div style={{ display: 'grid', gridTemplateColumns: job.auto_corrected && correctedUrl ? '1fr 1fr' : '1fr', gap: '2rem' }}>
              <div>
                <p style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-muted)', marginBottom: '1rem', fontWeight: 600 }}>Original Capture</p>
                {originalUrl ? (
                  <div style={{ borderRadius: '1rem', overflow: 'hidden', border: '1px solid var(--color-border)', backgroundColor: 'var(--color-bg-base)' }}>
                    <img src={originalUrl} alt="Original" style={{ width: '100%', display: 'block', objectFit: 'contain', maxHeight: '500px' }} />
                  </div>
                ) : (
                  <div style={{ width: '100%', height: '400px', backgroundColor: 'var(--color-border-soft)', borderRadius: '1rem' }} />
                )}
              </div>
              
              {job.auto_corrected && correctedUrl && (
                <div>
                  <p style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-verify-teal)', marginBottom: '1rem', fontWeight: 700 }}>AI Corrected</p>
                  <div style={{ borderRadius: '1rem', overflow: 'hidden', border: '2px solid var(--color-verify-teal)', backgroundColor: 'var(--color-bg-base)', boxShadow: '0 10px 20px -5px rgba(15,107,102,0.15)' }}>
                    <img src={correctedUrl} alt="Corrected" style={{ width: '100%', display: 'block', objectFit: 'contain', maxHeight: '500px' }} />
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Checklist & Verdict */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
          
          <div className="double-bezel animate-fade-up" style={{ animationDelay: '200ms' }}>
            <div className="double-bezel-inner">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '2rem', paddingBottom: '1.5rem', borderBottom: '1px solid var(--color-border)' }}>
                <div>
                  <div className="eyebrow">Telemetry</div>
                  <h3 style={{ fontSize: '1.5rem' }}>Compliance Matrix</h3>
                </div>
                <div className="mono" style={{ fontSize: '2.5rem', lineHeight: 1, fontWeight: 700, color: (job.compliance_score || 0) >= 80 ? 'var(--color-pass-green)' : 'var(--color-fail-crimson)' }}>
                  {job.compliance_score?.toFixed(1) || '0.0'}
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                {job.validation_results?.map((res: any, idx: number) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '1rem' }}>
                    <div style={{ width: '24px', height: '24px', borderRadius: '50%', backgroundColor: res.passed ? 'rgba(21,128,61,0.1)' : (res.fixable ? 'rgba(180,83,9,0.1)' : 'rgba(185,28,28,0.1)'), display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                      {getCheckIcon(res.passed, res.fixable)}
                    </div>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontWeight: 600, textTransform: 'capitalize', fontSize: '0.875rem', color: 'var(--color-ink-navy)', marginBottom: '0.25rem' }}>
                        {res.check_name.replace('_check', '').replace('_', ' ')}
                      </div>
                      <div style={{ color: 'var(--color-text-muted)', fontSize: '0.75rem', lineHeight: 1.4 }}>
                        {res.message}
                      </div>
                    </div>
                    <div className="mono" style={{ marginLeft: '1rem', fontWeight: 600, fontSize: '0.875rem', color: res.passed ? 'var(--color-ink-navy)' : (res.fixable ? 'var(--color-flag-amber)' : 'var(--color-fail-crimson)') }}>
                      {res.score.toFixed(0)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="double-bezel animate-fade-up" style={{ animationDelay: '300ms' }}>
            <div className="double-bezel-inner" style={{ padding: '2rem', textAlign: 'center' }}>
              <h3 style={{ fontSize: '1.25rem', marginBottom: '1.5rem' }}>Final Authorization</h3>
              
              {!finalVerdict ? (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                  <button 
                    onClick={() => setFinalVerdict('REJECTED')}
                    className="btn" 
                    style={{ backgroundColor: 'var(--color-border-soft)', color: 'var(--color-fail-crimson)' }}
                  >
                    Reject Entry
                  </button>
                  <button 
                    onClick={() => setFinalVerdict('APPROVED')}
                    className="btn btn-primary"
                  >
                    Approve Entry
                    <div className="btn-icon-wrapper">
                      <ShieldCheck size={14} />
                    </div>
                  </button>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1.5rem' }}>
                  {/* Stamp */}
                  <div style={{ 
                    display: 'inline-flex', 
                    alignItems: 'center',
                    justifyContent: 'center',
                    padding: '1.25rem 2.5rem',
                    borderRadius: '1rem',
                    border: `2px dashed ${finalVerdict === 'APPROVED' ? 'var(--color-pass-green)' : 'var(--color-fail-crimson)'}`,
                    backgroundColor: finalVerdict === 'APPROVED' ? 'rgba(21,128,61,0.05)' : 'rgba(185,28,28,0.05)',
                    color: finalVerdict === 'APPROVED' ? 'var(--color-pass-green)' : 'var(--color-fail-crimson)',
                    fontWeight: 800,
                    fontSize: '1.5rem',
                    letterSpacing: '0.1em',
                    transform: 'rotate(-2deg)',
                    width: '100%'
                  }}>
                    {finalVerdict}
                  </div>

                  {/* Download button — only shows on APPROVED */}
                  {finalVerdict === 'APPROVED' && downloadUrl && (
                    <button
                      onClick={handleDownload}
                      className="btn btn-primary"
                      style={{ width: '100%' }}
                    >
                      Download {job.auto_corrected ? 'AI-Corrected' : 'Approved'} Image
                      <div className="btn-icon-wrapper">
                        <Download size={14} />
                      </div>
                    </button>
                  )}

                  {/* Small helper text */}
                  <p style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', lineHeight: 1.5 }}>
                    {job.auto_corrected
                      ? 'The AI-enhanced version is ready for visa submission.'
                      : 'This image is compliance-ready for visa submission.'}
                  </p>
                </div>
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default ReviewDetail;
