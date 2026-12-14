import { useEffect, useState } from 'react'
import './App.css'

type Page = 'overview' | 'events' | 'detection' | 'generate'

interface SyntheticEvent {
  id: string
  timestamp: string
  category: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  source: string
  message: string
  synthetic: true
}

interface Detection {
  id: string
  status: 'open' | 'reviewing' | 'reviewed' | 'closed'
  severity: 'low' | 'medium' | 'high' | 'critical'
  anomaly_score: number
  matched_rules: Array<{ id: string; name: string; description: string; evidence: string }>
  explanation: string
  synthetic: true
}

interface Stats {
  events: number
  detections: number
  severityCounts: Record<string, number>
  statuses: Record<string, number>
  readiness: string
}

async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options?.headers },
  })
  if (!response.ok) throw new Error(`API request failed (${response.status})`)
  return response.json() as Promise<T>
}

function App() {
  const [page, setPage] = useState<Page>('overview')
  const [events, setEvents] = useState<SyntheticEvent[]>([])
  const [detections, setDetections] = useState<Detection[]>([])
  const [stats, setStats] = useState<Stats>({
    events: 0, detections: 0,
    severityCounts: {},
    statuses: {},
    readiness: 'connecting',
  })
  const [error, setError] = useState('')
  const [category, setCategory] = useState('')
  const [severity, setSeverity] = useState('')
  const [query, setQuery] = useState('')
  const [count, setCount] = useState(100)
  const [duration, setDuration] = useState(15)

  const refresh = async () => {
    try {
      const [eventResult, detectionResult, statsResult] = await Promise.all([
        apiRequest<{ events: SyntheticEvent[] }>('/events?page=1&pageSize=100'),
        apiRequest<{ detections: Detection[] }>('/detections?page=1&pageSize=100'),
        apiRequest<Stats>('/stats'),
      ])
      setError('')
      setEvents(eventResult.events)
      setDetections(detectionResult.detections)
      setStats(statsResult)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The local API could not be reached')
      setStats((current) => ({ ...current, readiness: 'unavailable' }))
    }
  }

  useEffect(() => { void refresh() }, [])

  const filtered = events.filter((event) =>
    (!category || event.category === category)
    && (!severity || event.severity === severity)
    && (!query || event.message.toLowerCase().includes(query.toLowerCase()) || event.source.toLowerCase().includes(query.toLowerCase()))
  )
  const visible = filtered

  const generate = async () => {
    setError('')
    try {
      await apiRequest('/synthetic/generate', {
        method: 'POST',
        body: JSON.stringify({ scenario: 'mixed', eventCount: count, durationMinutes: duration }),
      })
      await refresh()
      setPage('overview')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Synthetic generation failed')
    }
  }

  const nav: Array<[Page, string]> = [
    ['overview', 'Overview'], ['events', 'Event Search'], ['detection', 'Detection Detail'], ['generate', 'Synthetic Data'],
  ]

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <svg className="brand-mark" viewBox="0 0 40 40" aria-hidden="true">
            <rect x="1" y="1" width="38" height="38" rx="11" fill="#111c33" stroke="#263552" />
            <path d="M20 6 31 10v8c0 7.7-4.7 12.5-11 16-6.3-3.5-11-8.3-11-16v-8z" fill="#17264a" stroke="#5d8bff" strokeWidth="1.5" />
            <path d="M12.5 18.5c2-3.3 4.6-5 7.5-5s5.5 1.7 7.5 5c-2 3.3-4.6 5-7.5 5s-5.5-1.7-7.5-5Z" fill="none" stroke="#45d4c3" strokeWidth="1.8" />
            <circle cx="20" cy="18.5" r="2.3" fill="#45d4c3" />
          </svg>
          <span>Deception Analyst</span>
        </div>
        <div className="nav-label">Workspace</div>
        <nav aria-label="Primary">
          {nav.map(([id, label]) => <button key={id} className={page === id ? 'nav-item active' : 'nav-item'} onClick={() => setPage(id)}>{label}</button>)}
        </nav>
        <div className="synthetic-badge"><span className="dot" /> Synthetic-only environment</div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div><div className="eyebrow">LOCAL DEFENSIVE LAB</div><h1>{nav.find(([id]) => id === page)?.[1]}</h1></div>
          <div className="top-actions"><span className="badge">{stats.readiness === 'ok' ? 'Local API ready' : stats.readiness === 'connecting' ? 'Connecting' : 'API unavailable'}</span><button className="icon-button" onClick={() => void refresh()} aria-label="Refresh">↻</button></div>
        </header>
        {error && <div className="message error">The local API could not be reached. Check the backend and Elasticsearch. <button onClick={() => void refresh()}>Retry</button></div>}
        {page === 'overview' && <Overview stats={stats} events={visible} setPage={setPage} />}
        {page === 'events' && <EventsPanel events={visible} category={category} severity={severity} query={query} setCategory={setCategory} setSeverity={setSeverity} setQuery={setQuery} />}
        {page === 'detection' && <DetectionPanel detection={detections[0]} onReviewed={refresh} />}
        {page === 'generate' && <GeneratePanel count={count} duration={duration} setCount={setCount} setDuration={setDuration} generate={() => void generate()} />}
      </main>
    </div>
  )
}

function Overview({ stats, events, setPage }: { stats: Stats; events: SyntheticEvent[]; setPage: (page: Page) => void }) {
  const metrics = [
    ['Synthetic events', stats.events, 'blue'],
    ['Open findings', stats.detections, 'amber'],
    ['Critical severity', stats.severityCounts.critical ?? 0, 'red'],
    ['Under review', stats.statuses.reviewing ?? 0, 'teal'],
  ]
  return <>
    <section className="hero-card">
      <div className="hero-copy"><div className="eyebrow"><span className="dot" /> ANALYST SITUATION</div><h2>Synthetic evidence, explained.</h2><p>Review bounded local telemetry, matched rules, and anomaly baselines without real infrastructure targets.</p><div className="hero-actions"><button className="primary" onClick={() => setPage('events')}>Search events</button><button onClick={() => setPage('generate')}>Generate sample</button></div></div>
      <div className="hero-mesh" aria-hidden="true" />
    </section>
    <div className="metric-grid">{metrics.map(([label, value, tone]) => <article className="metric-card" key={String(label)}><div className={`metric-icon ${tone}`}>◆</div><div><div className="metric-label">{String(label)}</div><div className="metric-value">{String(value)}</div></div></article>)}</div>
    <section className="table-card"><div className="card-heading"><div><div className="eyebrow">RECENT ACTIVITY</div><h3>Detection summary</h3></div><span className="badge">{stats.detections} findings</span></div><EventTable events={events.slice(0, 5)} /></section>
  </>
}

function EventsPanel({ events, category, severity, query, setCategory, setSeverity, setQuery }: {
  events: SyntheticEvent[]; category: string; severity: string; query: string;
  setCategory: (value: string) => void; setSeverity: (value: string) => void; setQuery: (value: string) => void
}) {
  return <section className="search-card"><div className="card-heading"><div><div className="eyebrow">FILTERED TELEMETRY</div><h3>Event search</h3></div><span className="badge">{events.length} results</span></div><div className="filters">
    <label>Category<select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option><option value="authentication">Authentication</option><option value="identity">Identity</option><option value="network">Network</option><option value="endpoint">Endpoint</option></select></label>
    <label>Severity<select value={severity} onChange={(event) => setSeverity(event.target.value)}><option value="">All severities</option><option value="critical">Critical</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></label>
    <label>Text or source<input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search synthetic message" /></label>
  </div>{events.length ? <EventTable events={events} /> : <div className="empty-state"><h3>No synthetic events match</h3><p>Adjust the filters or generate a bounded sample.</p></div>}</section>
}

function EventTable({ events }: { events: SyntheticEvent[] }) {
  return <div className="table-wrap"><table><thead><tr><th>Timestamp</th><th>Category</th><th>Severity</th><th>Synthetic source</th><th>Message</th></tr></thead><tbody>{events.map((event) => <tr key={event.id}><td className="mono">{event.timestamp.replace('T', ' ').slice(0, 19)} UTC</td><td>{event.category}</td><td><span className={`severity ${event.severity}`}>{event.severity}</span></td><td className="source">{event.source}</td><td>{event.message}</td></tr>)}</tbody></table></div>
}

function DetectionPanel({ detection, onReviewed }: { detection: Detection | undefined; onReviewed: () => Promise<void> }) {
  const [status, setStatus] = useState<Detection['status']>(detection?.status ?? 'open')
  const [notes, setNotes] = useState('')
  const [reviewError, setReviewError] = useState('')
  const [saving, setSaving] = useState(false)

  if (!detection) {
    return <section className="empty-state"><h3>No detections to review</h3><p>Generate synthetic events or wait for the local worker to submit a batch.</p></section>
  }

  const saveReview = async () => {
    setSaving(true)
    setReviewError('')
    try {
      await apiRequest(`/detections/${detection.id}/review`, {
        method: 'POST',
        body: JSON.stringify({ status, notes }),
      })
      await onReviewed()
    } catch (caught) {
      setReviewError(caught instanceof Error ? caught.message : 'Could not save the disposition')
    } finally {
      setSaving(false)
    }
  }

  const finding = detection
  return <div className="detail-grid"><section className="evidence-card"><div className="card-heading"><div><div className="eyebrow">DETECTION {finding.id}</div><h3>{finding.matched_rules[0]?.name ?? 'Anomaly finding'}</h3></div><span className={`severity ${finding.severity}`}>{finding.severity}</span></div><div className="finding-summary"><span>Anomaly score</span><strong>{finding.anomaly_score.toFixed(2)}</strong><div className="score-track"><span style={{ width: `${finding.anomaly_score * 100}%` }} /></div></div><h4>Matched evidence</h4>{finding.matched_rules.map((rule) => <article className="rule-card" key={rule.id}><strong>{rule.name}</strong><p>{rule.description}</p><code>{rule.evidence}</code></article>)}</section>
  <section className="explanation-card"><div className="eyebrow">EXPLAINABLE RESULT</div><h3>Why this finding fired</h3><p>{finding.explanation}</p><div className="feature-list"><div><span>Source namespace</span><strong>synthetic.local</strong></div><div><span>Rule matches</span><strong>{finding.matched_rules.length}</strong></div><div><span>Model</span><strong>Isolation Forest</strong></div></div><label>Disposition<select value={status} onChange={(event) => setStatus(event.target.value as Detection['status'])}><option value="open">Open</option><option value="reviewing">Reviewing</option><option value="reviewed">Reviewed</option><option value="closed">Closed</option></select></label><label>Analyst notes<textarea value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Synthetic-only review note" /></label>{reviewError && <div className="message error" role="alert">{reviewError}</div>}<button className="primary review-button" onClick={() => void saveReview()} disabled={saving}>{saving ? 'Saving…' : 'Save disposition'}</button></section></div>
}

function GeneratePanel({ count, duration, setCount, setDuration, generate }: {
  count: number; duration: number; setCount: (value: number) => void; setDuration: (value: number) => void; generate: () => void
}) {
  return <section className="generate-card"><div className="eyebrow"><span className="dot" /> SYNTHETIC DATA PANEL</div><h3>Create bounded lab telemetry</h3><p>All generated records are explicitly marked synthetic and use only reserved <code>.synthetic.local</code> sources.</p><div className="generation-form"><label>Scenario<select disabled><option>Mixed authentication and network activity</option></select></label><label>Event count<input type="number" value={count} onChange={(event) => setCount(Math.min(100, Math.max(1, Number(event.target.value))))} /></label><label>Duration (minutes)<input type="number" value={duration} onChange={(event) => setDuration(Math.min(60, Math.max(1, Number(event.target.value))))} /></label><button className="primary" onClick={generate}>Generate synthetic events</button></div><div className="message">No exploit execution, credential collection, real host discovery, or countermeasures are performed.</div></section>
}

export default App
