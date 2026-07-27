import { useEffect, useState, useRef } from 'react';
import { API_BASE } from '../config';
import { useAuth } from '../context/AuthContext';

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

/* Animated counter hook */
const useCountUp = (target: number, duration = 1400, decimals = 0) => {
  const [value, setValue] = useState(0);
  const rafRef = useRef<number>(0);
  useEffect(() => {
    const start = performance.now();
    const tick = (now: number) => {
      const elapsed = now - start;
      const progress = Math.min(elapsed / duration, 1);
      // Ease-out expo
      const eased = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
      const current = parseFloat((eased * target).toFixed(decimals));
      setValue(current);
      if (progress < 1) rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafRef.current);
  }, [target, duration, decimals]);
  return value;
};

/* Single stat card */
const StatCard = ({
  label, value, unit = '', accent = false,
  delay = 0, size = 'md', decimals
}: {
  label: string; value: number; unit?: string;
  accent?: boolean; delay?: number; size?: 'sm' | 'md' | 'lg';
  decimals?: number;
}) => {
  const animatedVal = useCountUp(value, 1200, decimals ?? (unit === '%' || unit === '' ? 1 : 0));
  const fontSize = size === 'lg' ? '5rem' : size === 'md' ? '3.5rem' : '2.25rem';

  return (
    <div
      className={`double-bezel animate-fade-up${accent ? ' accent' : ''}`}
      style={{ animationDelay: `${delay}ms` }}
    >
      <div className="double-bezel-inner" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', minHeight: 180 }}>
        <span style={{ fontSize: '0.7rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.15em', color: accent ? 'var(--color-teal)' : 'var(--color-text-muted)', fontFamily: 'var(--font-mono)' }}>
          {label}
        </span>
        <div className="mono" style={{ fontSize, fontWeight: 800, letterSpacing: '-0.04em', lineHeight: 1, color: accent ? 'var(--color-teal)' : 'var(--color-text-primary)' }}>
          {animatedVal.toFixed(unit === '%' ? 1 : 0)}
          <span style={{ fontSize: `calc(${fontSize} * 0.42)`, color: accent ? 'rgba(45,212,191,0.5)' : 'var(--color-text-muted)', marginLeft: '0.15em' }}>{unit}</span>
        </div>
      </div>
    </div>
  );
};

/* Horizontal bar */
const BarRow = ({ label, count, max, idx }: { label: string; count: number; max: number; idx: number }) => {
  const pct = max > 0 ? (count / max) * 100 : 0;
  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr auto', gap: '1rem', alignItems: 'center' }}>
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.45rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <span className="mono" style={{ fontSize: '0.6rem', color: 'var(--color-text-muted)', minWidth: '1.4rem' }}>
              {String(idx + 1).padStart(2, '0')}
            </span>
            <span style={{ fontSize: '0.825rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              {label}
            </span>
          </div>
        </div>
        <div className="score-bar-track">
          <div
            className="score-bar-fill"
            style={{
              width: `${pct}%`,
              background: `linear-gradient(90deg, var(--color-red), rgba(239,68,68,0.5))`,
              transition: `width 1.2s ${idx * 80}ms var(--ease-spring)`,
            }}
          />
        </div>
      </div>
      <span className="mono" style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--color-red)', textAlign: 'right', minWidth: '2.5rem' }}>
        {count}
      </span>
    </div>
  );
};

const Dashboard = () => {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);

  const { token, logout } = useAuth();

  useEffect(() => {
    fetch(`${API_BASE}/api/v1/analytics`, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
      .then(r => {
        if (r.status === 401) {
          logout();
          throw new Error('Unauthorized');
        }
        if (!r.ok) throw new Error('Failed to fetch analytics');
        return r.json();
      })
      .then(d => { setData(d); setLoading(false); })
      .catch(() => setLoading(false));
  }, [token]);

  if (loading || !data) {
    return (
      <div style={{ paddingTop: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '50vh', gap: '1.5rem' }}>
        <div style={{ width: 40, height: 40, borderRadius: '50%', border: '2px solid var(--glass-border)', borderTopColor: 'var(--color-teal)', animation: 'spin 0.9s linear infinite' }} />
        <p className="mono" style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', letterSpacing: '0.15em', textTransform: 'uppercase' }}>
          Crunching telemetry…
        </p>
      </div>
    );
  }

  const counts = data.top_failure_reasons?.map(r => r.count) || [];
  const maxCount = Math.max(1, ...counts);

  return (
    <div style={{ paddingTop: 0 }}>

      {/* ── Page header ── */}
      <div className="animate-fade-up" style={{ marginBottom: '3rem' }}>
        <div className="eyebrow">Command Center</div>
        <h2 style={{ fontSize: 'clamp(2rem, 4vw, 3rem)', letterSpacing: '-0.03em', lineHeight: 1 }}>
          Analytics<br />
          <span style={{ color: 'var(--color-teal)' }}>Overview</span>
        </h2>
      </div>

      {/* ── Asymmetric Bento Grid ── */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(12, 1fr)', gap: '1.25rem' }}>

        {/* ── Approval Rate — hero card (col 1-8, row 1) ── */}
        <div
          className="double-bezel accent animate-fade-up delay-50"
          style={{ gridColumn: 'span 8' }}
        >
          <div className="double-bezel-inner" style={{
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            background: 'linear-gradient(145deg, rgba(45,212,191,0.07) 0%, var(--color-bg-surface) 70%)',
            padding: '2.5rem',
          }}>
            <div>
              <span className="mono" style={{ fontSize: '0.6rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.18em', color: 'var(--color-teal)' }}>
                Approval Rate
              </span>
              <p style={{ marginTop: '0.75rem', color: 'var(--color-text-secondary)', fontSize: '0.825rem', lineHeight: 1.7, maxWidth: 260 }}>
                Percentage of submissions that passed all 9 strict AI compliance layers without intervention.
              </p>
              {/* Mini bar */}
              <div style={{ marginTop: '1.5rem', width: 220 }}>
                <div className="score-bar-track" style={{ height: 4 }}>
                  <div className="score-bar-fill" style={{
                    width: `${data.pass_rate}%`,
                    background: 'linear-gradient(90deg, var(--color-teal), rgba(45,212,191,0.5))',
                  }} />
                </div>
              </div>
            </div>
            <div className="mono" style={{ fontSize: 'clamp(4rem, 8vw, 7rem)', fontWeight: 800, letterSpacing: '-0.05em', lineHeight: 1, color: 'var(--color-teal)', flexShrink: 0 }}>
              {data.pass_rate.toFixed(1)}<span style={{ fontSize: '40%', opacity: 0.5 }}>%</span>
            </div>
          </div>
        </div>

        {/* ── Total Submissions (col 9-12, row 1) ── */}
        <div style={{ gridColumn: 'span 4' }}>
          <StatCard label="Total Volume" value={data.total_submissions} unit="" delay={100} />
        </div>

        {/* ── Avg Compliance Score (col 1-4, row 2) ── */}
        <div style={{ gridColumn: 'span 4' }}>
          <StatCard label="Avg. Score" value={data.average_compliance_score} unit="%" delay={150} decimals={1} />
        </div>

        {/* ── Auto-Correction Rate (col 5-8, row 2) ── */}
        <div style={{ gridColumn: 'span 4' }}>
          <StatCard label="AI Fix Rate" value={data.auto_correction_rate} unit="%" delay={200} />
        </div>

        {/* ── Top failure reasons (col 9-12, rows 2-3 = tall) ── */}
        <div
          className="double-bezel animate-fade-up delay-100"
          style={{ gridColumn: 'span 4', gridRow: 'span 2' }}
        >
          <div className="double-bezel-inner" style={{ height: '100%', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div>
              <span className="mono" style={{ fontSize: '0.6rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.15em', color: 'var(--color-red)' }}>
                Top Failure Reasons
              </span>
              <p style={{ marginTop: '0.35rem', color: 'var(--color-text-muted)', fontSize: '0.75rem' }}>
                Most common reasons submissions fail validation
              </p>
            </div>

            <div className="divider" style={{ margin: 0 }} />

            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.35rem', flex: 1 }}>
              {data.top_failure_reasons.length === 0 ? (
                <p style={{ color: 'var(--color-text-muted)', fontSize: '0.825rem', textAlign: 'center', paddingTop: '2rem' }}>
                  No failure data yet
                </p>
              ) : (
                data.top_failure_reasons.map((item, i) => (
                  <BarRow key={i} label={item.issue} count={item.count} max={maxCount} idx={i} />
                ))
              )}
            </div>
          </div>
        </div>

        {/* ── System status strip (col 1-8, row 3) ── */}
        <div
          className="double-bezel animate-fade-up delay-250"
          style={{ gridColumn: 'span 8' }}
        >
          <div className="double-bezel-inner" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1.5rem', padding: '1.5rem 2rem' }}>
            {[
              { label: 'GPT-4o Vision', status: 'Online' },
              { label: 'MediaPipe Face', status: 'Online' },
              { label: 'Background AI', status: 'Online' },
              { label: 'OCR Engine', status: 'Online' },
              { label: 'Auto-Corrector', status: 'Online' },
            ].map(({ label, status }) => (
              <div key={label} style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                <span style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', fontWeight: 500 }}>{label}</span>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <div style={{ width: 6, height: 6, borderRadius: '50%', background: 'var(--color-green)', boxShadow: '0 0 6px var(--color-green)' }} />
                  <span className="mono" style={{ fontSize: '0.7rem', color: 'var(--color-green)', fontWeight: 600 }}>{status}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

      </div>{/* end grid */}
    </div>
  );
};

export default Dashboard;
