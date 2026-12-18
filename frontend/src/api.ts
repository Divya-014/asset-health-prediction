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

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = String(error?.config?.url || '')
    if (error?.response?.status === 401 && !url.includes('/auth/login') && !url.includes('/auth/signup')) {
      window.dispatchEvent(new Event('auth:unauthorized'))
    }
    return Promise.reject(error)
  },
)

export function getErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const apiError = error.response?.data?.error
    if (apiError) {
      const firstDetail = Array.isArray(apiError.details) ? apiError.details[0]?.msg : undefined
      return firstDetail ? `${apiError.message} (${firstDetail})` : String(apiError.message || fallback)
    }
    if (typeof error.response?.data?.detail === 'string') {
      return error.response.data.detail
    }
  }
  return fallback
}

export type UserRole = 'Admin' | 'Maintenance Manager' | 'Technician'

export interface User {
  id: string
  full_name: string
  email: string
  role: UserRole
  is_active: boolean
}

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

export interface ScoreReason {
  feature: string
  label: string
  impact: string
}

export interface HealthScore {
  asset_id: string
  scored_at: string
  data_status: string
  is_stale: boolean
  health_score: number | null
  failure_probability: number | null
  health_band: string | null
  rul_hours: number | null
  top_reasons: ScoreReason[]
}

export interface RecommendationResponse {
  asset_id: string
  health_band: string | null
  recommendation: string
  uses_template: boolean
}

export interface SensorReading {
  id: string
  asset_id: string
  timestamp: string
  temperature: number
  vibration: number
  pressure: number
  power_draw: number
  runtime_hours: number | null
  is_valid: boolean
}

export interface MaintenanceHistory {
  id: string
  asset_id: string
  work_order_id: string | null
  performed_by: string | null
  work_done: string
  performed_at: string
  notes: string | null
}

export interface ReadingUploadResult {
  asset_id: string
  accepted: number
  duplicates: number
  rejected: number
}
