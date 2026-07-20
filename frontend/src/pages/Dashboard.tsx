import { useEffect, useState } from 'react';
import { Activity, CheckCircle, XCircle, Zap, ShieldAlert, TrendingUp } from 'lucide-react';
import { API_BASE } from '../config';

interface TopIssue {
  issue: string;
  count: number;
}

interface AnalyticsData {
  total_submissions: number;
  pass_rate: number;
  average_compliance_score: number;
  auto_correction_rate: number;
  top_failure_reasons: TopIssue[];
}

const Dashboard = () => {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/api/v1/analytics`)
      .then(res => res.json())
      .then(d => {
        setData(d);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error fetching analytics", err);
        setLoading(false);
      });
  }, []);

  if (loading || !data) {
    return (
      <div className="container animate-fade-up">
        <div className="double-bezel" style={{ maxWidth: '400px', margin: '0 auto' }}>
          <div className="double-bezel-inner" style={{ textAlign: 'center', color: 'var(--color-text-muted)' }}>
            <Activity className="animate-spin" style={{ margin: '0 auto 1rem', display: 'block' }} />
            Crunching telemetry data...
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: 0 }}>
      <div className="animate-fade-up" style={{ marginBottom: '3rem' }}>
        <div className="eyebrow">Command Center</div>
        <h2 style={{ fontSize: '2.5rem', letterSpacing: '-0.02em' }}>Analytics Dashboard</h2>
      </div>

      {/* The Asymmetrical Bento Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '2rem' }}>
        
        {/* Total Submissions (col-span-4) */}
        <div className="double-bezel animate-fade-up" style={{ gridColumn: 'span 4', animationDelay: '100ms' }}>
          <div className="double-bezel-inner" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ width: '40px', height: '40px', borderRadius: '50%', backgroundColor: 'var(--color-border-soft)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.5rem' }}>
                <Activity size={20} color="var(--color-ink-navy)" />
              </div>
              <h3 style={{ fontSize: '1rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>Total Volume</h3>
            </div>
            <div className="mono" style={{ fontSize: '3.5rem', fontWeight: 700, lineHeight: 1, marginTop: '2rem' }}>
              {data.total_submissions.toLocaleString()}
            </div>
          </div>
        </div>

        {/* Pass Rate (col-span-8) */}
        <div className="double-bezel animate-fade-up" style={{ gridColumn: 'span 8', animationDelay: '150ms' }}>
          <div className="double-bezel-inner" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', backgroundColor: 'var(--color-ink-navy)', color: 'white' }}>
            <div>
              <div style={{ width: '40px', height: '40px', borderRadius: '50%', backgroundColor: 'rgba(255,255,255,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.5rem' }}>
                <CheckCircle size={20} color="white" />
              </div>
              <h3 style={{ fontSize: '1rem', color: 'rgba(255,255,255,0.7)', fontWeight: 600 }}>Approval Rate</h3>
              <p style={{ marginTop: '0.5rem', color: 'rgba(255,255,255,0.5)', fontSize: '0.875rem', maxWidth: '300px' }}>
                Percentage of documents that successfully passed all 9 strict AI validation layers.
              </p>
            </div>
            <div className="mono" style={{ fontSize: '6rem', fontWeight: 700, lineHeight: 1, letterSpacing: '-0.04em', color: 'var(--color-pass-green)' }}>
              {data.pass_rate.toFixed(1)}<span style={{ fontSize: '3rem', color: 'white' }}>%</span>
            </div>
          </div>
        </div>

        {/* Average Score (col-span-4) */}
        <div className="double-bezel animate-fade-up" style={{ gridColumn: 'span 4', animationDelay: '200ms' }}>
          <div className="double-bezel-inner" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ width: '40px', height: '40px', borderRadius: '50%', backgroundColor: 'rgba(15,107,102,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.5rem' }}>
                <TrendingUp size={20} color="var(--color-verify-teal)" />
              </div>
              <h3 style={{ fontSize: '1rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>Avg. Compliance Score</h3>
            </div>
            <div className="mono" style={{ fontSize: '3.5rem', fontWeight: 700, lineHeight: 1, marginTop: '2rem', color: data.average_compliance_score > 80 ? 'var(--color-pass-green)' : 'var(--color-flag-amber)' }}>
              {data.average_compliance_score.toFixed(1)}
            </div>
          </div>
        </div>

        {/* Auto Correction Rate (col-span-4) */}
        <div className="double-bezel animate-fade-up" style={{ gridColumn: 'span 4', animationDelay: '250ms' }}>
          <div className="double-bezel-inner" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ width: '40px', height: '40px', borderRadius: '50%', backgroundColor: 'rgba(180,83,9,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: '1.5rem' }}>
                <Zap size={20} color="var(--color-flag-amber)" />
              </div>
              <h3 style={{ fontSize: '1rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>Auto-Correction Rate</h3>
            </div>
            <div className="mono" style={{ fontSize: '3.5rem', fontWeight: 700, lineHeight: 1, marginTop: '2rem' }}>
              {data.auto_correction_rate.toFixed(1)}<span style={{ fontSize: '1.5rem', color: 'var(--color-text-muted)' }}>%</span>
            </div>
          </div>
        </div>

        {/* Top Failure Reasons (col-span-4) */}
        <div className="double-bezel animate-fade-up" style={{ gridColumn: 'span 4', animationDelay: '300ms', gridRow: 'span 2' }}>
          <div className="double-bezel-inner" style={{ backgroundColor: 'rgba(185,28,28,0.02)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
              <div style={{ width: '32px', height: '32px', borderRadius: '50%', backgroundColor: 'rgba(185,28,28,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <ShieldAlert size={16} color="var(--color-fail-crimson)" />
              </div>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 700 }}>Top Failure Reasons</h3>
            </div>
            
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
              {data.top_failure_reasons.map((issue, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    <div className="mono" style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', fontWeight: 600 }}>0{idx + 1}</div>
                    <div style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--color-ink-navy)', lineHeight: 1.4 }}>{issue.issue}</div>
                  </div>
                  <div className="mono" style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--color-fail-crimson)' }}>
                    {issue.count.toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
