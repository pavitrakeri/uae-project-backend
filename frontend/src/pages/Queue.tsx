import { useRef, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Clock, CheckCircle, XCircle, AlertTriangle, UploadCloud } from 'lucide-react';
import { API_BASE } from '../config';

interface JobSummary {
  job_id: string;
  filename: string;
  status: string;
  score: number | null;
}

const Queue = () => {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const fetchJobs = () => {
    fetch(`${API_BASE}/api/v1/jobs`)
      .then(res => res.json())
      .then(data => {
        setJobs(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error fetching jobs", err);
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${API_BASE}/api/v1/images/upload`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        // Redirect directly to the review page for the newly uploaded job
        navigate(`/review/${data.job_id}`);
      } else {
        const errData = await response.json();
        alert(`Upload failed: ${errData.detail}`);
      }
    } catch (err) {
      console.error("Upload error", err);
      alert("An error occurred during upload.");
    } finally {
      setIsUploading(false);
      // Reset input so the same file can be uploaded again if needed
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const getStatusChip = (status: string) => {
    switch (status) {
      case 'PASSED':
        return <span className="status-chip pass"><CheckCircle size={14} className="mr-1" /> PASSED</span>;
      case 'FAILED':
        return <span className="status-chip fail"><XCircle size={14} className="mr-1" /> FAILED</span>;
      case 'VALIDATING':
      case 'UPLOADED':
        return <span className="status-chip pending"><Clock size={14} className="mr-1" /> {status}</span>;
      default:
        return <span className="status-chip flag"><AlertTriangle size={14} className="mr-1" /> {status}</span>;
    }
  };

  if (loading) {
    return <div className="card">Loading queue data...</div>;
  }

  return (
    <div className="container animate-fade-up" style={{ paddingTop: 0 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: '2rem' }}>
        <div>
          <div className="eyebrow">Terminal</div>
          <h2 style={{ fontSize: '2rem' }}>Submission Queue</h2>
        </div>
        <div>
          <input 
            type="file" 
            ref={fileInputRef} 
            onChange={handleFileChange} 
            accept=".jpg,.jpeg,.png,.pdf" 
            style={{ display: 'none' }} 
          />
          <button 
            className="btn btn-primary" 
            onClick={handleUploadClick}
            disabled={isUploading}
          >
            {isUploading ? 'Validating...' : 'Submit Document'}
            <div className="btn-icon-wrapper">
              <UploadCloud size={14} />
            </div>
          </button>
        </div>
      </div>
      
      <div className="double-bezel">
        <div className="double-bezel-inner" style={{ padding: 0, overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead style={{ backgroundColor: 'var(--color-bg-base)', borderBottom: '1px solid var(--color-border)' }}>
              <tr>
                <th style={{ padding: '1.25rem 1.5rem', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)' }}>Job ID</th>
                <th style={{ padding: '1.25rem 1.5rem', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)' }}>Filename</th>
                <th style={{ padding: '1.25rem 1.5rem', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)' }}>Score</th>
                <th style={{ padding: '1.25rem 1.5rem', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)' }}>Status</th>
                <th style={{ padding: '1.25rem 1.5rem', fontWeight: 600, fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {jobs.length === 0 ? (
                <tr>
                  <td colSpan={5} style={{ padding: '4rem 2rem', textAlign: 'center', color: 'var(--color-text-muted)' }}>
                    No submissions found.
                  </td>
                </tr>
              ) : (
                jobs.map((job) => (
                  <tr key={job.job_id} style={{ borderBottom: '1px solid var(--color-border)' }}>
                    <td className="mono" style={{ padding: '1.25rem 1.5rem', fontSize: '0.875rem' }}>
                      {job.job_id.split('-')[0]}
                    </td>
                    <td style={{ padding: '1.25rem 1.5rem', fontWeight: 600 }}>{job.filename}</td>
                    <td className="mono" style={{ padding: '1.25rem 1.5rem', fontWeight: 600 }}>
                      {job.score !== null ? job.score.toFixed(1) : '-'}
                    </td>
                    <td style={{ padding: '1.25rem 1.5rem' }}>{getStatusChip(job.status)}</td>
                    <td style={{ padding: '1.25rem 1.5rem' }}>
                      <Link to={`/review/${job.job_id}`} className="btn" style={{ padding: '0.5rem 1rem', fontSize: '0.75rem', backgroundColor: 'var(--color-bg-base)', color: 'var(--color-ink-navy)', border: '1px solid var(--color-border)' }}>
                        Review
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default Queue;
