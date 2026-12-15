import { useEffect, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Bell,
  Building2,
  CheckCircle2,
  ChevronRight,
  LayoutDashboard,
  LogOut,
  Search,
  Settings,
  Wrench,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from './api'
import type { Alert, Asset, AssetTrend, DashboardSummary, WorkOrder } from './api'

type Page = 'overview' | 'assets' | 'alerts' | 'work-orders'

function LoginPage({ onLogin }: { onLogin: () => void }) {
  const [email, setEmail] = useState('admin@example.com')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      const response = await api.post('/auth/login', { email, password })
      localStorage.setItem('asset_health_token', response.data.access_token)
      onLogin()
    } catch {
      setError('Login failed. Check the email and password.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login-page">
      <section className="login-brand">
        <div className="brand-mark"><Activity size={28} /></div>
        <p className="eyebrow">Asset intelligence</p>
        <h1>Keep every asset<br />one step ahead.</h1>
        <p className="login-copy">Predict risk, organize maintenance, and keep critical equipment healthy.</p>
      </section>
      <section className="login-panel">
        <form className="login-card" onSubmit={submit}>
          <div>
            <p className="eyebrow">Welcome back</p>
            <h2>Sign in</h2>
          </div>
          <label>
            Email
            <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" required />
          </label>
          <label>
            Password
            <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" required />
          </label>
          {error && <p className="form-error">{error}</p>}
          <button className="primary-button" disabled={loading} type="submit">
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
          <p className="demo-note">Demo: admin@example.com / admin123</p>
        </form>
      </section>
    </main>
  )
}

function Sidebar({ page, onNavigate, onLogout }: {
  page: Page
  onNavigate: (page: Page) => void
  onLogout: () => void
}) {
  const items = [
    { id: 'overview' as const, label: 'Overview', icon: LayoutDashboard },
    { id: 'assets' as const, label: 'Assets', icon: Building2 },
    { id: 'alerts' as const, label: 'Alerts', icon: Bell },
    { id: 'work-orders' as const, label: 'Work orders', icon: Wrench },
  ]
  return (
    <aside className="sidebar">
      <div className="side-brand">
        <div className="brand-mark small"><Activity size={18} /></div>
        <div><strong>Asset Health</strong><span>Operations</span></div>
      </div>
      <nav>
        {items.map((item) => {
          const Icon = item.icon
          return (
            <button key={item.id} className={page === item.id ? 'nav-item active' : 'nav-item'} onClick={() => onNavigate(item.id)}>
              <Icon size={18} />
              {item.label}
            </button>
          )
        })}
      </nav>
      <div className="sidebar-bottom">
        <button className="nav-item"><Settings size={18} /> Settings</button>
        <button className="nav-item" onClick={onLogout}><LogOut size={18} /> Sign out</button>
      </div>
    </aside>
  )
}

function Overview({ summary, trends }: { summary: DashboardSummary | null, trends: AssetTrend[] }) {
  const chartAssets = trends.filter((asset) => asset.trend.length).slice(0, 5)
  const chartData = chartAssets[0]?.trend.map((point, index) => {
    const row: Record<string, string | number | null> = { date: point.scored_at.slice(5, 10) }
    chartAssets.forEach((asset) => {
      row[asset.name] = asset.trend[index]?.health_score ?? null
    })
    return row
  }) ?? []
  const chartColors = ['#16855b', '#5b8c85', '#d2a85d', '#b66a5b', '#7b86a8']

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Operations overview</p><h1>Good morning</h1></div>
        <button className="icon-button" title="Search"><Search size={19} /></button>
      </header>

      <section className="metric-grid">
        <Metric label="Active assets" value={summary?.active_assets ?? 0} color="blue" icon={<Building2 size={20} />} />
        <Metric label="Healthy assets" value={summary?.good ?? 0} color="green" icon={<CheckCircle2 size={20} />} />
        <Metric label="Watch" value={summary?.watch ?? 0} color="amber" icon={<Activity size={20} />} />
        <Metric label="Critical" value={summary?.critical ?? 0} color="red" icon={<AlertTriangle size={20} />} />
        <Metric label="Open work orders" value={summary?.open_work_orders ?? 0} color="blue" icon={<Wrench size={20} />} />
        <Metric label="Open alerts" value={summary?.open_alerts ?? 0} color="red" icon={<Bell size={20} />} />
      </section>

      <section className="dashboard-grid">
        <article className="card chart-card">
          <div className="card-heading">
            <div><p className="eyebrow">Health trend</p><h2>Asset scores</h2></div>
            <span className="status-pill">Last 30 snapshots</span>
          </div>
          <div className="chart-box">
            {chartData.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#dfe7e2" vertical={false} />
                  <XAxis dataKey="date" stroke="#8a978f" tickLine={false} axisLine={false} />
                  <YAxis domain={[0, 100]} stroke="#8a978f" tickLine={false} axisLine={false} />
                  <Tooltip />
                  {chartAssets.map((asset, index) => (
                    <Area
                      key={asset.asset_id}
                      type="monotone"
                      dataKey={asset.name}
                      stroke={chartColors[index]}
                      fill={chartColors[index]}
                      fillOpacity={index === 0 ? 0.12 : 0}
                      strokeWidth={2}
                    />
                  ))}
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="empty-chart"><Activity size={26} /><p>No trend data yet</p></div>
            )}
          </div>
        </article>

        <article className="card attention-card">
          <div className="card-heading">
            <div><p className="eyebrow">Needs attention</p><h2>Risk watchlist</h2></div>
          </div>
          <div className="watchlist">
            {trends.filter((asset) => asset.health_band && asset.health_band !== 'Good').slice(0, 5).map((asset) => (
              <div className="watch-row" key={asset.asset_id}>
                <div className={`asset-avatar ${asset.asset_type}`}>{asset.asset_type.slice(0, 1).toUpperCase()}</div>
                <div className="watch-name"><strong>{asset.name}</strong><span>{asset.asset_type}</span></div>
                <span className={`band ${asset.health_band?.toLowerCase()}`}>{asset.health_band}</span>
                <ChevronRight size={17} />
              </div>
            ))}
            {!trends.some((asset) => asset.health_band && asset.health_band !== 'Good') && (
              <div className="empty-state">No elevated-risk assets.</div>
            )}
          </div>
        </article>
      </section>
    </div>
  )
}

function Metric({ label, value, color, icon }: {
  label: string
  value: number
  color: string
  icon: ReactNode
}) {
  return (
    <article className="metric-card">
      <div className={`metric-icon ${color}`}>{icon}</div>
      <div><span>{label}</span><strong>{value}</strong></div>
      <ArrowUpRight className="metric-arrow" size={16} />
    </article>
  )
}

function AssetsPage() {
  const [assets, setAssets] = useState<Asset[]>([])
  const [trends, setTrends] = useState<AssetTrend[]>([])
  const [search, setSearch] = useState('')
  useEffect(() => {
    Promise.all([api.get('/assets'), api.get('/dashboard/trend')])
      .then(([assetResponse, trendResponse]) => {
        setAssets(assetResponse.data)
        setTrends(trendResponse.data)
      })
      .catch(() => {
        setAssets([])
        setTrends([])
      })
  }, [])
  const filtered = assets.filter((asset) => `${asset.name} ${asset.asset_type} ${asset.location}`.toLowerCase().includes(search.toLowerCase()))
  const trendByAsset = new Map(trends.map((trend) => [trend.asset_id, trend]))

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Asset register</p><h1>Assets</h1></div>
        <div className="search-box"><Search size={17} /><input placeholder="Search assets" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
      </header>
      <section className="card table-card">
        <table>
          <thead><tr><th>Asset</th><th>Type</th><th>Location</th><th>Make / Model</th><th>Health</th><th>Status</th></tr></thead>
          <tbody>
            {filtered.map((asset) => (
              (() => {
                const trend = trendByAsset.get(asset.id)
                return (
              <tr key={asset.id}>
                <td><div className="table-asset"><div className={`asset-avatar ${asset.asset_type}`}>{asset.asset_type.slice(0, 1).toUpperCase()}</div><strong>{asset.name}</strong></div></td>
                <td>{asset.asset_type}</td>
                <td>{asset.location}</td>
                <td>{asset.make || '—'} {asset.model || ''}</td>
                <td>{trend?.health_band ? <span className={`band ${trend.health_band.toLowerCase()}`}>{trend.health_band} · {trend.current_health_score ?? '—'}</span> : <span className="status-inactive">No score</span>}</td>
                <td><span className={asset.is_active ? 'status-active' : 'status-inactive'}>{asset.is_active ? 'Active' : 'Inactive'}</span></td>
              </tr>
                )
              })()
            ))}
          </tbody>
        </table>
        {!filtered.length && <div className="empty-state">No assets found.</div>}
      </section>
    </div>
  )
}

function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [filter, setFilter] = useState('open')

  useEffect(() => {
    api.get('/alerts', { params: { open_only: filter === 'open' } })
      .then((response) => setAlerts(response.data))
      .catch(() => setAlerts([]))
  }, [filter])

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Monitoring</p><h1>Alerts</h1></div>
        <div className="segmented">
          <button className={filter === 'open' ? 'active' : ''} onClick={() => setFilter('open')}>Open</button>
          <button className={filter === 'all' ? 'active' : ''} onClick={() => setFilter('all')}>All</button>
        </div>
      </header>
      <section className="card table-card">
        <table>
          <thead><tr><th>Alert</th><th>Severity</th><th>Occurrences</th><th>Last seen</th><th>Status</th></tr></thead>
          <tbody>
            {alerts.map((alert) => (
              <tr key={alert.id}>
                <td><strong>{alert.title}</strong><span className="table-subtext">{alert.message}</span></td>
                <td><span className={`priority ${alert.severity}`}>{alert.severity}</span></td>
                <td>{alert.occurrence_count}</td>
                <td>{new Date(alert.last_seen).toLocaleString()}</td>
                <td><span className={alert.status === 'open' ? 'status-work open' : 'status-work closed'}>{alert.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
        {!alerts.length && <div className="empty-state">No alerts found.</div>}
      </section>
    </div>
  )
}

function WorkOrdersPage() {
  const [orders, setOrders] = useState<WorkOrder[]>([])
  const [filter, setFilter] = useState('')
  useEffect(() => {
    api.get('/work-orders').then((response) => setOrders(response.data)).catch(() => setOrders([]))
  }, [])
  const filtered = orders.filter((order) => `${order.title} ${order.status} ${order.priority}`.toLowerCase().includes(filter.toLowerCase()))

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Maintenance</p><h1>Work orders</h1></div>
        <div className="search-box"><Search size={17} /><input placeholder="Filter work orders" value={filter} onChange={(event) => setFilter(event.target.value)} /></div>
      </header>
      <section className="card table-card">
        <table>
          <thead><tr><th>Work order</th><th>Priority</th><th>Status</th><th>Created</th></tr></thead>
          <tbody>
            {filtered.map((order) => (
              <tr key={order.id}>
                <td><strong>{order.title}</strong><span className="table-subtext">{order.description || 'No description'}</span></td>
                <td><span className={`priority ${order.priority}`}>{order.priority}</span></td>
                <td><span className={`status-work ${order.status}`}>{order.status}</span></td>
                <td>{new Date(order.created_at).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!filtered.length && <div className="empty-state">No work orders found.</div>}
      </section>
    </div>
  )
}

export default function App() {
  const [authenticated, setAuthenticated] = useState(Boolean(localStorage.getItem('asset_health_token')))
  const [page, setPage] = useState<Page>('overview')
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [trends, setTrends] = useState<AssetTrend[]>([])
  const location = useLocation()
  const navigate = useNavigate()

  useEffect(() => {
    if (!authenticated) return
    Promise.all([api.get('/dashboard'), api.get('/dashboard/trend')])
      .then(([summaryResponse, trendResponse]) => {
        setSummary(summaryResponse.data)
        setTrends(trendResponse.data)
      })
      .catch(() => {
        setSummary(null)
        setTrends([])
      })
  }, [authenticated, location.pathname])

  function logout() {
    localStorage.removeItem('asset_health_token')
    setAuthenticated(false)
    navigate('/')
  }

  if (!authenticated) {
    return <Routes><Route path="*" element={<LoginPage onLogin={() => setAuthenticated(true)} />} /></Routes>
  }

  return (
    <div className="app-shell">
      <Sidebar page={page} onNavigate={setPage} onLogout={logout} />
      <main className="main-area">
        {page === 'overview' && <Overview summary={summary} trends={trends} />}
        {page === 'assets' && <AssetsPage />}
        {page === 'alerts' && <AlertsPage />}
        {page === 'work-orders' && <WorkOrdersPage />}
      </main>
    </div>
  )
}
