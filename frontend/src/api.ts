import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('asset_health_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export interface DashboardSummary {
  active_assets: number
  good: number
  watch: number
  critical: number
  insufficient_data: number
  stale: number
  open_work_orders: number
  predicted_failures: number
  open_alerts: number
}

export interface Asset {
  id: string
  name: string
  asset_type: string
  location: string
  make: string | null
  model: string | null
  serial_number: string | null
  install_date: string | null
  is_active: boolean
  created_at: string
}

export interface WorkOrder {
  id: string
  asset_id: string
  alert_id: string | null
  technician_id: string | null
  title: string
  description: string | null
  work_done: string | null
  status: string
  priority: string
  created_at: string
  completed_at: string | null
}

export interface AssetTrend {
  asset_id: string
  name: string
  asset_type: string
  current_health_score: number | null
  health_band: string | null
  is_stale: boolean
  trend: Array<{
    scored_at: string
    health_score: number | null
    health_band: string | null
  }>
}

export interface Alert {
  id: string
  asset_id: string
  issue_key: string
  title: string
  message: string
  severity: string
  status: string
  occurrence_count: number
  first_seen: string
  last_seen: string
}
