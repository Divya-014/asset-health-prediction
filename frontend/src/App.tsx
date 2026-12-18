import { useCallback, useEffect, useState } from 'react'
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
  Plus,
  Search,
  Settings,
  Wrench,
  X,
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
import { api, getErrorMessage } from './api'
import type { Alert, Asset, AssetTrend, DashboardSummary, User, WorkOrder } from './api'
import { AssetDetailModal } from './components/AssetDetailModal'
import { SettingsPage } from './components/SettingsPage'

type Page = 'overview' | 'assets' | 'alerts' | 'work-orders' | 'settings'
const ASSET_TYPES = ['chiller', 'pump', 'generator', 'ahu', 'elevator'] as const
const PRIORITIES = ['low', 'medium', 'high', 'critical'] as const

function LoginPage({ onLogin }: { onLogin: () => void }) {
  const [mode, setMode] = useState<'login' | 'signup'>('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('admin@example.com')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  function switchMode(nextMode: 'login' | 'signup') {
    setMode(nextMode)
    setError('')
    if (nextMode === 'signup') {
      setEmail('')
      setPassword('')
    } else {
      setEmail('admin@example.com')
      setPassword('admin123')
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (mode === 'signup') {
        await api.post('/auth/signup', { full_name: fullName, email, password })
      }
      const response = await api.post('/auth/login', { email, password })
      localStorage.setItem('asset_health_token', response.data.access_token)
      onLogin()
    } catch (err) {
      setError(
        getErrorMessage(
          err,
          mode === 'signup'
            ? 'Could not create account. Check your details.'
            : 'Login failed. Check the email and password.',
        ),
      )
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
            <p className="eyebrow">{mode === 'login' ? 'Welcome back' : 'New technician account'}</p>
            <h2>{mode === 'login' ? 'Sign in' : 'Create account'}</h2>
          </div>

          <div className="segmented">
            <button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => switchMode('login')}>
              Sign in
            </button>
            <button type="button" className={mode === 'signup' ? 'active' : ''} onClick={() => switchMode('signup')}>
              Sign up
            </button>
          </div>

          {mode === 'signup' && (
            <label>
              Full name
              <input
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                minLength={2}
                placeholder="Jane Doe"
                required
              />
            </label>
          )}
          <label>
            Email
            <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" required />
          </label>
          <label>
            Password
            <input
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              type="password"
              minLength={mode === 'signup' ? 8 : undefined}
              required
            />
          </label>
          {error && <p className="form-error">{error}</p>}
          <button className="primary-button" disabled={loading} type="submit">
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
          {mode === 'login' ? (
            <p className="demo-note">Demo: admin@example.com / admin123 · manager@example.com / manager123 · tech@example.com / tech123</p>
          ) : (
            <p className="demo-note">New accounts register with the Technician role.</p>
          )}
        </form>
      </section>
    </main>
  )
}

function Sidebar({
  page,
  currentUser,
  onNavigate,
  onLogout,
}: {
  page: Page
  currentUser: User | null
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
        {currentUser && (
          <div className="user-pill">
            <strong>{currentUser.full_name}</strong>
            <span>{currentUser.role}</span>
          </div>
        )}
        <button className={page === 'settings' ? 'nav-item active' : 'nav-item'} onClick={() => onNavigate('settings')}>
          <Settings size={18} /> Settings
        </button>
        <button className="nav-item" onClick={onLogout}><LogOut size={18} /> Sign out</button>
      </div>
    </aside>
  )
}

function Overview({
  summary,
  trends,
  onNavigate,
  onSelectAsset,
}: {
  summary: DashboardSummary | null
  trends: AssetTrend[]
  onNavigate: (page: Page) => void
  onSelectAsset: (assetId: string) => void
}) {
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
        <button className="icon-button" title="Search assets" onClick={() => onNavigate('assets')}>
          <Search size={19} />
        </button>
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
              <button
                type="button"
                className="watch-row clickable-row"
                key={asset.asset_id}
                onClick={() => onSelectAsset(asset.asset_id)}
              >
                <div className={`asset-avatar ${asset.asset_type}`}>{asset.asset_type.slice(0, 1).toUpperCase()}</div>
                <div className="watch-name"><strong>{asset.name}</strong><span>{asset.asset_type}</span></div>
                <span className={`band ${asset.health_band?.toLowerCase()}`}>{asset.health_band}</span>
                <ChevronRight size={17} />
              </button>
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

function AssetsPage({
  currentUser,
  refreshTick,
  onSelectAsset,
  onUpdated,
}: {
  currentUser: User | null
  refreshTick: number
  onSelectAsset: (assetId: string) => void
  onUpdated: () => void
}) {
  const [assets, setAssets] = useState<Asset[]>([])
  const [trends, setTrends] = useState<AssetTrend[]>([])
  const [search, setSearch] = useState('')
  const [activeOnly, setActiveOnly] = useState(true)
  const [error, setError] = useState('')

  // Add / Edit modal state
  const [editingAsset, setEditingAsset] = useState<Asset | null>(null)
  const [showAssetForm, setShowAssetForm] = useState(false)
  const [name, setName] = useState('')
  const [assetType, setAssetType] = useState<string>('pump')
  const [location, setLocation] = useState('')
  const [make, setMake] = useState('')
  const [model, setModel] = useState('')
  const [serialNumber, setSerialNumber] = useState('')
  const [installDate, setInstallDate] = useState('')
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')

  const isAdmin = currentUser?.role === 'Admin'

  const loadAssets = useCallback(() => {
    Promise.all([
      api.get<Asset[]>('/assets', { params: { active_only: activeOnly } }),
      api.get<AssetTrend[]>('/dashboard/trend'),
    ])
      .then(([assetResponse, trendResponse]) => {
        setAssets(assetResponse.data)
        setTrends(trendResponse.data)
        setError('')
      })
      .catch((err) => {
        setAssets([])
        setTrends([])
        setError(getErrorMessage(err, 'Failed to load assets.'))
      })
  }, [activeOnly])

  useEffect(() => {
    loadAssets()
  }, [loadAssets, refreshTick])

  function openCreateModal() {
    setEditingAsset(null)
    setName('')
    setAssetType('pump')
    setLocation('')
    setMake('')
    setModel('')
    setSerialNumber('')
    setInstallDate('')
    setFormError('')
    setShowAssetForm(true)
  }

  function openEditModal(asset: Asset) {
    setEditingAsset(asset)
    setName(asset.name)
    setAssetType(asset.asset_type)
    setLocation(asset.location)
    setMake(asset.make || '')
    setModel(asset.model || '')
    setSerialNumber(asset.serial_number || '')
    setInstallDate(asset.install_date || '')
    setFormError('')
    setShowAssetForm(true)
  }

  async function submitAsset(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setFormError('')
    const payload = {
      name,
      asset_type: assetType,
      location,
      make: make.trim() || null,
      model: model.trim() || null,
      serial_number: serialNumber.trim() || null,
      install_date: installDate.trim() || null,
    }
    try {
      if (editingAsset) {
        await api.patch(`/assets/${editingAsset.id}`, payload)
      } else {
        await api.post('/assets', payload)
      }
      setShowAssetForm(false)
      loadAssets()
      onUpdated()
    } catch (err) {
      setFormError(getErrorMessage(err, 'Could not save asset.'))
    } finally {
      setSaving(false)
    }
  }

  async function deactivateAsset(asset: Asset) {
    if (!window.confirm(`Deactivate "${asset.name}"? Historical readings and logs will be preserved.`)) {
      return
    }
    try {
      await api.delete(`/assets/${asset.id}`)
      loadAssets()
      onUpdated()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not deactivate asset.'))
    }
  }

  const filtered = assets.filter((asset) =>
    `${asset.name} ${asset.asset_type} ${asset.location} ${asset.serial_number || ''}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  )
  const trendByAsset = new Map(trends.map((trend) => [trend.asset_id, trend]))

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Asset register</p><h1>Assets</h1></div>
        <div className="header-controls">
          <div className="segmented">
            <button className={activeOnly ? 'active' : ''} onClick={() => setActiveOnly(true)}>Active</button>
            <button className={!activeOnly ? 'active' : ''} onClick={() => setActiveOnly(false)}>All</button>
          </div>
          <div className="search-box">
            <Search size={17} />
            <input placeholder="Search assets" value={search} onChange={(event) => setSearch(event.target.value)} />
          </div>
          {isAdmin && (
            <button className="primary-button compact" onClick={openCreateModal}>
              <Plus size={16} /> Add asset
            </button>
          )}
        </div>
      </header>

      {error && <p className="form-error">{error}</p>}

      <section className="card table-card">
        <table>
          <thead>
            <tr>
              <th>Asset</th>
              <th>Type</th>
              <th>Location</th>
              <th>Make / Model</th>
              <th>Health</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((asset) => {
              const trend = trendByAsset.get(asset.id)
              return (
                <tr key={asset.id}>
                  <td>
                    <button type="button" className="link-cell" onClick={() => onSelectAsset(asset.id)}>
                      <div className="table-asset">
                        <div className={`asset-avatar ${asset.asset_type}`}>{asset.asset_type.slice(0, 1).toUpperCase()}</div>
                        <div>
                          <strong>{asset.name}</strong>
                          {asset.serial_number && <span className="table-subtext">SN: {asset.serial_number}</span>}
                        </div>
                      </div>
                    </button>
                  </td>
                  <td>{asset.asset_type}</td>
                  <td>{asset.location}</td>
                  <td>{asset.make || '—'} {asset.model || ''}</td>
                  <td>
                    {trend?.health_band ? (
                      <span className={`band ${trend.health_band.toLowerCase()}`}>
                        {trend.health_band} · {trend.current_health_score ?? '—'}
                      </span>
                    ) : (
                      <span className="status-inactive">{trend?.is_stale ? 'Stale / none' : 'No score'}</span>
                    )}
                  </td>
                  <td>
                    <span className={asset.is_active ? 'status-active' : 'status-inactive'}>
                      {asset.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td>
                    <div className="inline-actions">
                      <button className="secondary-button small" onClick={() => onSelectAsset(asset.id)}>
                        Inspect
                      </button>
                      {isAdmin && (
                        <>
                          <button className="secondary-button small" onClick={() => openEditModal(asset)}>
                            Edit
                          </button>
                          {asset.is_active && (
                            <button className="danger-button small" onClick={() => deactivateAsset(asset)}>
                              Retire
                            </button>
                          )}
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        {!filtered.length && <div className="empty-state">No assets found.</div>}
      </section>

      {showAssetForm && (
        <div className="modal-backdrop" onClick={() => setShowAssetForm(false)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <p className="eyebrow">Asset register</p>
                <h2>{editingAsset ? 'Edit asset' : 'Add new asset'}</h2>
              </div>
              <button className="icon-button" onClick={() => setShowAssetForm(false)}><X size={18} /></button>
            </div>
            <form className="form-stack" onSubmit={submitAsset}>
              <div className="form-grid-2">
                <label>
                  Name
                  <input value={name} onChange={(e) => setName(e.target.value)} minLength={2} required />
                </label>
                <label>
                  Asset type
                  <select value={assetType} onChange={(e) => setAssetType(e.target.value)}>
                    {ASSET_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
                  </select>
                </label>
                <label>
                  Location
                  <input value={location} onChange={(e) => setLocation(e.target.value)} required />
                </label>
                <label>
                  Serial number (optional)
                  <input value={serialNumber} onChange={(e) => setSerialNumber(e.target.value)} />
                </label>
                <label>
                  Make (optional)
                  <input value={make} onChange={(e) => setMake(e.target.value)} />
                </label>
                <label>
                  Model (optional)
                  <input value={model} onChange={(e) => setModel(e.target.value)} />
                </label>
                <label>
                  Install date (optional)
                  <input type="date" value={installDate} onChange={(e) => setInstallDate(e.target.value)} />
                </label>
              </div>
              {formError && <p className="form-error">{formError}</p>}
              <div className="modal-footer">
                <button type="button" className="secondary-button" onClick={() => setShowAssetForm(false)}>Cancel</button>
                <button type="submit" className="primary-button compact" disabled={saving}>
                  {saving ? 'Saving...' : editingAsset ? 'Save changes' : 'Create asset'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function AlertsPage({
  currentUser,
  refreshTick,
  onSelectAsset,
  onUpdated,
}: {
  currentUser: User | null
  refreshTick: number
  onSelectAsset: (assetId: string) => void
  onUpdated: () => void
}) {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [assets, setAssets] = useState<Asset[]>([])
  const [filter, setFilter] = useState('open')
  const [closingId, setClosingId] = useState<string | null>(null)
  const [error, setError] = useState('')

  const canManage = currentUser?.role === 'Admin' || currentUser?.role === 'Maintenance Manager'

  const loadAlerts = useCallback(() => {
    Promise.all([
      api.get<Alert[]>('/alerts', { params: { open_only: filter === 'open' } }),
      api.get<Asset[]>('/assets', { params: { active_only: false } }),
    ])
      .then(([alertRes, assetRes]) => {
        setAlerts(alertRes.data)
        setAssets(assetRes.data)
        setError('')
      })
      .catch((err) => {
        setAlerts([])
        setError(getErrorMessage(err, 'Failed to load alerts.'))
      })
  }, [filter])

  useEffect(() => {
    loadAlerts()
  }, [loadAlerts, refreshTick])

  async function closeAlert(alertId: string) {
    setClosingId(alertId)
    setError('')
    try {
      await api.post(`/alerts/${alertId}/close`)
      loadAlerts()
      onUpdated()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not close alert.'))
    } finally {
      setClosingId(null)
    }
  }

  const assetNameById = new Map(assets.map((a) => [a.id, a.name]))

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Monitoring</p><h1>Alerts</h1></div>
        <div className="segmented">
          <button className={filter === 'open' ? 'active' : ''} onClick={() => setFilter('open')}>Open</button>
          <button className={filter === 'all' ? 'active' : ''} onClick={() => setFilter('all')}>All</button>
        </div>
      </header>

      {error && <p className="form-error">{error}</p>}

      <section className="card table-card">
        <table>
          <thead>
            <tr>
              <th>Alert</th>
              <th>Asset</th>
              <th>Severity</th>
              <th>Occurrences</th>
              <th>Last seen</th>
              <th>Status</th>
              {canManage && <th>Action</th>}
            </tr>
          </thead>
          <tbody>
            {alerts.map((alert) => (
              <tr key={alert.id}>
                <td><strong>{alert.title}</strong><span className="table-subtext">{alert.message}</span></td>
                <td>
                  <button type="button" className="link-cell" onClick={() => onSelectAsset(alert.asset_id)}>
                    {assetNameById.get(alert.asset_id) ?? alert.asset_id}
                  </button>
                </td>
                <td><span className={`priority ${alert.severity}`}>{alert.severity}</span></td>
                <td>{alert.occurrence_count}</td>
                <td>{new Date(alert.last_seen).toLocaleString()}</td>
                <td><span className={alert.status === 'open' ? 'status-work open' : 'status-work closed'}>{alert.status}</span></td>
                {canManage && (
                  <td>
                    {alert.status === 'open' ? (
                      <button
                        className="secondary-button small"
                        disabled={closingId === alert.id}
                        onClick={() => closeAlert(alert.id)}
                      >
                        {closingId === alert.id ? 'Closing...' : 'Close'}
                      </button>
                    ) : (
                      <span className="table-subtext">—</span>
                    )}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
        {!alerts.length && <div className="empty-state">No alerts found.</div>}
      </section>
    </div>
  )
}

function WorkOrdersPage({
  currentUser,
  refreshTick,
  onSelectAsset,
  onUpdated,
}: {
  currentUser: User | null
  refreshTick: number
  onSelectAsset: (assetId: string) => void
  onUpdated: () => void
}) {
  const [orders, setOrders] = useState<WorkOrder[]>([])
  const [assets, setAssets] = useState<Asset[]>([])
  const [technicians, setTechnicians] = useState<User[]>([])
  const [filter, setFilter] = useState('')
  const [error, setError] = useState('')

  // Create WO modal
  const [showCreate, setShowCreate] = useState(false)
  const [assetId, setAssetId] = useState('')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [priority, setPriority] = useState<string>('medium')
  const [creating, setCreating] = useState(false)

  // Assign modal
  const [assigningOrder, setAssigningOrder] = useState<WorkOrder | null>(null)
  const [technicianId, setTechnicianId] = useState('')
  const [assigning, setAssigning] = useState(false)

  // Complete modal
  const [completingOrder, setCompletingOrder] = useState<WorkOrder | null>(null)
  const [workDone, setWorkDone] = useState('')
  const [notes, setNotes] = useState('')
  const [completing, setCompleting] = useState(false)

  const [modalError, setModalError] = useState('')

  const canManage = currentUser?.role === 'Admin' || currentUser?.role === 'Maintenance Manager'

  const loadData = useCallback(async () => {
    try {
      const requests: [Promise<{ data: WorkOrder[] }>, Promise<{ data: Asset[] }>] = [
        api.get<WorkOrder[]>('/work-orders'),
        api.get<Asset[]>('/assets', { params: { active_only: false } }),
      ]
      const [ordersRes, assetsRes] = await Promise.all(requests)
      setOrders(ordersRes.data)
      setAssets(assetsRes.data)
      if (!assetId && assetsRes.data.length) {
        setAssetId(assetsRes.data[0].id)
      }
      if (canManage) {
        const techRes = await api.get<User[]>('/users/technicians')
        setTechnicians(techRes.data)
      }
      setError('')
    } catch (err) {
      setOrders([])
      setError(getErrorMessage(err, 'Failed to load work orders.'))
    }
  }, [canManage])

  useEffect(() => {
    loadData()
  }, [loadData, refreshTick])

  async function submitCreate(event: FormEvent) {
    event.preventDefault()
    setCreating(true)
    setModalError('')
    try {
      await api.post('/work-orders', {
        asset_id: assetId,
        title,
        description: description.trim() || null,
        priority,
      })
      setShowCreate(false)
      setTitle('')
      setDescription('')
      await loadData()
      onUpdated()
    } catch (err) {
      setModalError(getErrorMessage(err, 'Could not create work order.'))
    } finally {
      setCreating(false)
    }
  }

  function openAssignModal(order: WorkOrder) {
    setAssigningOrder(order)
    setTechnicianId(order.technician_id || technicians[0]?.id || '')
    setModalError('')
  }

  async function submitAssign(event: FormEvent) {
    event.preventDefault()
    if (!assigningOrder) return
    setAssigning(true)
    setModalError('')
    try {
      await api.patch(`/work-orders/${assigningOrder.id}/assign`, { technician_id: technicianId.trim() })
      setAssigningOrder(null)
      await loadData()
      onUpdated()
    } catch (err) {
      setModalError(getErrorMessage(err, 'Could not assign technician.'))
    } finally {
      setAssigning(false)
    }
  }

  function openCompleteModal(order: WorkOrder) {
    setCompletingOrder(order)
    setWorkDone('')
    setNotes('')
    setModalError('')
  }

  async function submitComplete(event: FormEvent) {
    event.preventDefault()
    if (!completingOrder) return
    setCompleting(true)
    setModalError('')
    try {
      await api.post(`/work-orders/${completingOrder.id}/complete`, {
        work_done: workDone,
        notes: notes.trim() || null,
      })
      setCompletingOrder(null)
      await loadData()
      onUpdated()
    } catch (err) {
      setModalError(getErrorMessage(err, 'Could not complete work order.'))
    } finally {
      setCompleting(false)
    }
  }

  const assetNameById = new Map(assets.map((a) => [a.id, a.name]))
  const techNameById = new Map(technicians.map((t) => [t.id, t.full_name]))

  const filtered = orders.filter((order) => {
    const assetName = assetNameById.get(order.asset_id) || ''
    return `${order.title} ${assetName} ${order.status} ${order.priority}`
      .toLowerCase()
      .includes(filter.toLowerCase())
  })

  return (
    <div className="page-stack">
      <header className="page-header">
        <div><p className="eyebrow">Maintenance</p><h1>Work orders</h1></div>
        <div className="header-controls">
          <div className="search-box">
            <Search size={17} />
            <input placeholder="Filter work orders" value={filter} onChange={(event) => setFilter(event.target.value)} />
          </div>
          {canManage && (
            <button
              className="primary-button compact"
              onClick={() => {
                setModalError('')
                setShowCreate(true)
              }}
            >
              <Plus size={16} /> New work order
            </button>
          )}
        </div>
      </header>

      {error && <p className="form-error">{error}</p>}

      <section className="card table-card">
        <table>
          <thead>
            <tr>
              <th>Work order</th>
              <th>Asset</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Assignee</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((order) => {
              const canComplete =
                order.status !== 'closed' &&
                (canManage || (currentUser && order.technician_id === currentUser.id))
              return (
                <tr key={order.id}>
                  <td>
                    <strong>{order.title}</strong>
                    <span className="table-subtext">
                      {order.work_done ? `Completed: ${order.work_done}` : order.description || 'No description'}
                    </span>
                  </td>
                  <td>
                    <button type="button" className="link-cell" onClick={() => onSelectAsset(order.asset_id)}>
                      {assetNameById.get(order.asset_id) ?? order.asset_id}
                    </button>
                  </td>
                  <td><span className={`priority ${order.priority}`}>{order.priority}</span></td>
                  <td><span className={`status-work ${order.status}`}>{order.status}</span></td>
                  <td>
                    {order.technician_id
                      ? techNameById.get(order.technician_id) ??
                        (currentUser?.id === order.technician_id ? currentUser.full_name : order.technician_id.slice(0, 8))
                      : 'Unassigned'}
                  </td>
                  <td>{new Date(order.created_at).toLocaleDateString()}</td>
                  <td>
                    <div className="inline-actions">
                      {canManage && order.status !== 'closed' && (
                        <button className="secondary-button small" onClick={() => openAssignModal(order)}>
                          Assign
                        </button>
                      )}
                      {canComplete && (
                        <button className="primary-button small" onClick={() => openCompleteModal(order)}>
                          Complete
                        </button>
                      )}
                      {order.status === 'closed' && <span className="table-subtext">Closed</span>}
                    </div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
        {!filtered.length && <div className="empty-state">No work orders found.</div>}
      </section>

      {showCreate && (
        <div className="modal-backdrop" onClick={() => setShowCreate(false)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div><p className="eyebrow">Maintenance</p><h2>Create work order</h2></div>
              <button className="icon-button" onClick={() => setShowCreate(false)}><X size={18} /></button>
            </div>
            <form className="form-stack" onSubmit={submitCreate}>
              <label>
                Asset
                <select value={assetId} onChange={(e) => setAssetId(e.target.value)} required>
                  {assets.filter((a) => a.is_active).map((a) => (
                    <option key={a.id} value={a.id}>{a.name} ({a.location})</option>
                  ))}
                </select>
              </label>
              <label>
                Title
                <input value={title} onChange={(e) => setTitle(e.target.value)} minLength={2} required />
              </label>
              <label>
                Priority
                <select value={priority} onChange={(e) => setPriority(e.target.value)}>
                  {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </label>
              <label>
                Description (optional)
                <textarea rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
              </label>
              {modalError && <p className="form-error">{modalError}</p>}
              <div className="modal-footer">
                <button type="button" className="secondary-button" onClick={() => setShowCreate(false)}>Cancel</button>
                <button type="submit" className="primary-button compact" disabled={creating}>
                  {creating ? 'Creating...' : 'Create work order'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {assigningOrder && (
        <div className="modal-backdrop" onClick={() => setAssigningOrder(null)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div><p className="eyebrow">Work order assignment</p><h2>{assigningOrder.title}</h2></div>
              <button className="icon-button" onClick={() => setAssigningOrder(null)}><X size={18} /></button>
            </div>
            <form className="form-stack" onSubmit={submitAssign}>
              {technicians.length ? (
                <label>
                  Select technician
                  <select value={technicianId} onChange={(e) => setTechnicianId(e.target.value)} required>
                    {technicians.map((tech) => (
                      <option key={tech.id} value={tech.id}>
                        {tech.full_name} ({tech.email})
                      </option>
                    ))}
                  </select>
                </label>
              ) : (
                <p className="table-subtext">No active technicians found in the system.</p>
              )}
              {modalError && <p className="form-error">{modalError}</p>}
              <div className="modal-footer">
                <button type="button" className="secondary-button" onClick={() => setAssigningOrder(null)}>Cancel</button>
                <button type="submit" className="primary-button compact" disabled={assigning || !technicians.length}>
                  {assigning ? 'Assigning...' : 'Assign technician'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {completingOrder && (
        <div className="modal-backdrop" onClick={() => setCompletingOrder(null)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div><p className="eyebrow">Complete maintenance</p><h2>{completingOrder.title}</h2></div>
              <button className="icon-button" onClick={() => setCompletingOrder(null)}><X size={18} /></button>
            </div>
            <form className="form-stack" onSubmit={submitComplete}>
              <label>
                Work done
                <textarea
                  rows={3}
                  value={workDone}
                  onChange={(e) => setWorkDone(e.target.value)}
                  placeholder="Describe repair, calibration, or part replacement..."
                  minLength={2}
                  required
                />
              </label>
              <label>
                Notes (optional)
                <input value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Additional observations" />
              </label>
              {modalError && <p className="form-error">{modalError}</p>}
              <div className="modal-footer">
                <button type="button" className="secondary-button" onClick={() => setCompletingOrder(null)}>Cancel</button>
                <button type="submit" className="primary-button compact" disabled={completing}>
                  {completing ? 'Completing...' : 'Complete & log history'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [authenticated, setAuthenticated] = useState(Boolean(localStorage.getItem('asset_health_token')))
  const [currentUser, setCurrentUser] = useState<User | null>(null)
  const [page, setPage] = useState<Page>('overview')
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [trends, setTrends] = useState<AssetTrend[]>([])
  const [selectedAssetId, setSelectedAssetId] = useState<string | null>(null)
  const [refreshTick, setRefreshTick] = useState(0)
  const location = useLocation()
  const navigate = useNavigate()

  const logout = useCallback(() => {
    localStorage.removeItem('asset_health_token')
    setAuthenticated(false)
    setCurrentUser(null)
    setSelectedAssetId(null)
    navigate('/')
  }, [navigate])

  useEffect(() => {
    const handleUnauthorized = () => logout()
    window.addEventListener('auth:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized)
  }, [logout])

  const loadOverviewAndUser = useCallback(() => {
    if (!authenticated) return
    Promise.all([
      api.get<User>('/auth/me'),
      api.get<DashboardSummary>('/dashboard'),
      api.get<AssetTrend[]>('/dashboard/trend'),
    ])
      .then(([userResponse, summaryResponse, trendResponse]) => {
        setCurrentUser(userResponse.data)
        setSummary(summaryResponse.data)
        setTrends(trendResponse.data)
      })
      .catch(() => {
        setSummary(null)
        setTrends([])
      })
  }, [authenticated])

  useEffect(() => {
    loadOverviewAndUser()
  }, [loadOverviewAndUser, location.pathname, refreshTick])

  if (!authenticated) {
    return <Routes><Route path="*" element={<LoginPage onLogin={() => setAuthenticated(true)} />} /></Routes>
  }

  const triggerRefresh = () => setRefreshTick((tick) => tick + 1)

  return (
    <div className="app-shell">
      <Sidebar page={page} currentUser={currentUser} onNavigate={setPage} onLogout={logout} />
      <main className="main-area">
        {page === 'overview' && (
          <Overview
            summary={summary}
            trends={trends}
            onNavigate={setPage}
            onSelectAsset={setSelectedAssetId}
          />
        )}
        {page === 'assets' && (
          <AssetsPage
            currentUser={currentUser}
            refreshTick={refreshTick}
            onSelectAsset={setSelectedAssetId}
            onUpdated={triggerRefresh}
          />
        )}
        {page === 'alerts' && (
          <AlertsPage
            currentUser={currentUser}
            refreshTick={refreshTick}
            onSelectAsset={setSelectedAssetId}
            onUpdated={triggerRefresh}
          />
        )}
        {page === 'work-orders' && (
          <WorkOrdersPage
            currentUser={currentUser}
            refreshTick={refreshTick}
            onSelectAsset={setSelectedAssetId}
            onUpdated={triggerRefresh}
          />
        )}
        {page === 'settings' && (
          <SettingsPage currentUser={currentUser} onUserUpdated={triggerRefresh} />
        )}
      </main>

      {selectedAssetId && (
        <AssetDetailModal
          assetId={selectedAssetId}
          onClose={() => setSelectedAssetId(null)}
          onUpdated={triggerRefresh}
        />
      )}
    </div>
  )
}
