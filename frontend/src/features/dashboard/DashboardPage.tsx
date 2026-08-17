import { useEffect, useState, useMemo, useCallback } from 'react'
import { Link } from 'react-router-dom'
import api from '../../api/client'
import { useAuth } from '../../auth/AuthContext'

interface ProjectConsumption {
  project_id: string
  project_name: string
  project_type: string
  total_budget: string | null
  total_consumed: string
  percent_consumed: string | null
  currency: string
  monthly_burn_rate: string | null
  prev_month_burn_rate: string | null
  burn_rate_trend: string | null
  projected_overrun_date: string | null
  run_rate_status: string | null
  budget_utilization_pct: string | null
  sow_end_date: string | null
}

interface ClientConsumption {
  client_id: string
  client_name: string
  projects: ProjectConsumption[]
  total_budget: string | null
  total_consumed: string
  currency: string
}

interface CurrencyTotal {
  currency: string
  total_consumed: string
  total_budget: string | null
}

interface StatusChange {
  project_name: string
  from_status: string
  to_status: string
  action: string
}

interface DashboardData {
  total_clients: number
  total_active_sows: number
  total_consumed: string
  total_budget: string | null
  tm_consumed: string
  fixed_consumed: string
  fixed_budget: string | null
  current_month_consumed: string
  prev_month_consumed: string
  currency_totals: CurrencyTotal[]
  tm_currency_totals: CurrencyTotal[]
  fixed_currency_totals: CurrencyTotal[]
  current_month_currency_totals: CurrencyTotal[]
  clients: ClientConsumption[]
  status_changes: StatusChange[]
}

interface Anomaly {
  type: string
  severity: string
  message: string
  employee_name: string
  project_name: string
}

interface Alert {
  sow_id: string
  sow_number: string
  project_name: string
  client_name: string
  alert_type: string
  message: string
  percent_consumed?: string
  days_remaining?: number
  sow_end_date?: string
}

interface EmployeeUtil {
  employee_id: string
  employee_name: string
  emp_code: string
  project_name: string
  client_name: string
  hours_logged: string
  expected_hours: string
  utilization_pct: string
}

interface UtilizationData {
  period_start: string
  period_end: string
  employees: EmployeeUtil[]
}

const CURRENCY_SYMBOLS: Record<string, string> = {
  USD: '$', EUR: '€', GBP: '£', INR: '₹',
}

function formatMoney(value: string | null | undefined, currency?: string): string {
  if (!value) return `${CURRENCY_SYMBOLS[currency || 'USD'] || currency || '$'}0`
  const num = parseFloat(value)
  if (isNaN(num)) return `${CURRENCY_SYMBOLS[currency || 'USD'] || currency || '$'}0`
  const sym = CURRENCY_SYMBOLS[currency || 'USD'] || currency || '$'
  return sym + num.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
}

function getProgressBarColor(runRateStatus: string | null): string {
  if (runRateStatus === 'ON_TRACK') return 'bg-green-500'
  if (runRateStatus === 'WILL_EXHAUST_EARLY') return 'bg-red-500'
  if (runRateStatus === 'UNDER_UTILIZING') return 'bg-amber-500'
  return 'bg-gray-400'
}

function getAlertSeverity(alert: Alert): 'critical' | 'warning' {
  if (alert.percent_consumed && parseFloat(alert.percent_consumed) > 90) return 'critical'
  if (alert.days_remaining !== undefined && alert.days_remaining <= 7) return 'critical'
  return 'warning'
}

function getBurnTrendIcon(trend: string | null): string {
  if (trend === 'UP') return '↑'
  if (trend === 'DOWN') return '↓'
  if (trend === 'FLAT') return '→'
  return ''
}

function getBurnTrendColor(trend: string | null): string {
  if (trend === 'UP') return 'text-green-600'
  if (trend === 'DOWN') return 'text-red-600'
  if (trend === 'FLAT') return 'text-gray-500'
  return 'text-gray-400'
}

function getRunRateLabel(status: string | null): string {
  if (status === 'ON_TRACK') return 'On Track'
  if (status === 'WILL_EXHAUST_EARLY') return 'Will Exhaust Early'
  if (status === 'UNDER_UTILIZING') return 'Under-utilizing'
  return '--'
}

function getRunRateColor(status: string | null): string {
  if (status === 'ON_TRACK') return 'text-green-700 bg-green-50 border-green-200'
  if (status === 'WILL_EXHAUST_EARLY') return 'text-red-700 bg-red-50 border-red-200'
  if (status === 'UNDER_UTILIZING') return 'text-amber-700 bg-amber-50 border-amber-200'
  return 'text-gray-500 bg-gray-50 border-gray-200'
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '--'
  const d = new Date(dateStr)
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' })
}

function formatFullDate(dateStr: string | null): string {
  if (!dateStr) return '--'
  const d = new Date(dateStr)
  return d.toLocaleDateString('en-US', { day: 'numeric', month: 'short', year: 'numeric' })
}

function getUtilColor(pct: number): string {
  if (pct >= 80 && pct <= 100) return 'bg-green-500'
  if (pct >= 60 || pct > 100) return 'bg-amber-500'
  return 'bg-red-500'
}

function getUtilTextColor(pct: number): string {
  if (pct >= 80 && pct <= 100) return 'text-green-700'
  if (pct >= 60 || pct > 100) return 'text-amber-700'
  return 'text-red-700'
}

export default function DashboardPage() {
  const { user } = useAuth()
  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [utilization, setUtilization] = useState<UtilizationData | null>(null)
  const [utilMonth, setUtilMonth] = useState(() => {
    const now = new Date()
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [expandedClients, setExpandedClients] = useState<Set<string>>(new Set())
  const [baseCurrency, setBaseCurrency] = useState<string>('USD')
  const [exchangeRates, setExchangeRates] = useState<Record<string, number>>({})
  const [collapsedSections, setCollapsedSections] = useState<Set<string>>(new Set())
  const [donutFilter, setDonutFilter] = useState<string | null>(null)
  const [donutTooltip, setDonutTooltip] = useState<{ x: number; y: number; name: string; value: string; pct: string } | null>(null)

  const utilPeriod = useMemo(() => {
    const [year, month] = utilMonth.split('-').map(Number)
    const start = `${year}-${String(month).padStart(2, '0')}-01`
    const lastDay = new Date(year, month, 0).getDate()
    const end = `${year}-${String(month).padStart(2, '0')}-${String(lastDay).padStart(2, '0')}`
    return { start, end }
  }, [utilMonth])

  const [anomalies, setAnomalies] = useState<Anomaly[]>([])
  const [forecastQ, setForecastQ] = useState('')
  const [forecastAnswer, setForecastAnswer] = useState<string | null>(null)
  const [forecastLoading, setForecastLoading] = useState(false)
  const [utilizationAll, setUtilizationAll] = useState<UtilizationData | null>(null)
  const [utilLoading, setUtilLoading] = useState(false)
  const [anomaliesLoading, setAnomaliesLoading] = useState(false)
  const [anomaliesFetched, setAnomaliesFetched] = useState(false)

  // Core data: dashboard + alerts + config
  useEffect(() => {
    async function fetchData() {
      try {
        setLoading(true)
        setError(null)
        const [dashboardRes, alertsRes, configRes] = await Promise.all([
          api.get<DashboardData>('/consumption/dashboard'),
          api.get<Alert[]>('/consumption/alerts', {
            params: { threshold_pct: 80, days_warning: 30 },
          }),
          api.get<{ base_currency: string; exchange_rates: Record<string, number> }>('/config').catch(() => ({ data: { base_currency: 'USD', exchange_rates: {} } })),
        ])
        setDashboard(dashboardRes.data)
        setAlerts(alertsRes.data)
        setBaseCurrency(configRes.data.base_currency)
        setExchangeRates(configRes.data.exchange_rates)
      } catch (err: unknown) {
        const message =
          err instanceof Error ? err.message : 'Failed to load dashboard data'
        setError(message)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  // Lazy-load utilization only when section is expanded
  useEffect(() => {
    if (collapsedSections.has('utilization')) return
    async function fetchUtilization() {
      setUtilLoading(true)
      try {
        const [monthRes, allRes] = await Promise.all([
          api.get<UtilizationData>('/consumption/utilization', {
            params: { period_start: utilPeriod.start, period_end: utilPeriod.end },
          }),
          api.get<UtilizationData>('/consumption/utilization', {
            params: { period_start: utilPeriod.start, period_end: utilPeriod.end, all_time: true },
          }),
        ])
        setUtilization(monthRes.data)
        setUtilizationAll(allRes.data)
      } catch {
        setUtilization(null)
        setUtilizationAll(null)
      } finally {
        setUtilLoading(false)
      }
    }
    fetchUtilization()
  }, [utilPeriod, collapsedSections])

  // Lazy-load AI anomalies only when section is expanded
  useEffect(() => {
    if (collapsedSections.has('aiInsights') || anomaliesFetched) return
    async function fetchAnomalies() {
      setAnomaliesLoading(true)
      try {
        const res = await api.get<Anomaly[]>('/insights/anomalies')
        setAnomalies(res.data)
      } catch {
        setAnomalies([])
      } finally {
        setAnomaliesLoading(false)
        setAnomaliesFetched(true)
      }
    }
    fetchAnomalies()
  }, [collapsedSections, anomaliesFetched])

  function toggleSection(section: string) {
    setCollapsedSections(prev => {
      const next = new Set(prev)
      if (next.has(section)) next.delete(section)
      else next.add(section)
      return next
    })
  }

  function toggleClient(clientId: string) {
    setExpandedClients((prev) => {
      const next = new Set(prev)
      if (next.has(clientId)) {
        next.delete(clientId)
      } else {
        next.add(clientId)
      }
      return next
    })
  }

  const askForecast = useCallback(async () => {
    if (!forecastQ.trim()) return
    setForecastLoading(true)
    setForecastAnswer(null)
    try {
      const res = await api.post<{ answer: string }>('/insights/forecast', { question: forecastQ })
      setForecastAnswer(res.data.answer)
    } catch {
      setForecastAnswer('Failed to get forecast. Check AI API key configuration.')
    } finally {
      setForecastLoading(false)
    }
  }, [forecastQ])


  if (loading) {
    return (
      <div className="space-y-8 animate-pulse">
        <div>
          <div className="h-7 w-40 bg-surface-100 rounded mb-2"></div>
          <div className="h-4 w-24 bg-surface-100 rounded"></div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="p-6 rounded-xl border border-surface-100 bg-white">
              <div className="h-4 w-20 bg-surface-100 rounded mb-3"></div>
              <div className="h-8 w-28 bg-surface-100 rounded"></div>
            </div>
          ))}
        </div>
        <div className="space-y-3">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="h-16 rounded-xl border border-surface-100 bg-white"></div>
          ))}
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-center">
        <p className="text-red-800 font-medium">Error loading dashboard</p>
        <p className="text-red-600 text-sm mt-1">{error}</p>
      </div>
    )
  }

  if (!dashboard) return null

  const primaryCurrency = dashboard.clients.length > 0 ? dashboard.clients[0].currency : 'USD'

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
          {(() => {
            const hour = new Date().getHours()
            const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening'
            return `${greeting}, ${user?.name?.split(' ')[0] || 'there'}`
          })()}
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Here's your consumption overview
        </p>
      </div>

      {/* Summary Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="relative overflow-hidden p-5 rounded-2xl bg-gradient-to-br from-white to-indigo-50 border border-indigo-100 shadow-sm">
          <div className="absolute top-0 right-0 w-16 h-16 bg-indigo-100/40 rounded-full -translate-y-4 translate-x-4"></div>
          <div className="relative">
            <div className="w-9 h-9 rounded-lg bg-indigo-100 flex items-center justify-center mb-3">
              <svg className="w-5 h-5 text-indigo-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
            </div>
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">Total Clients</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{dashboard.total_clients}</p>
          </div>
        </div>

        <div className="relative overflow-hidden p-5 rounded-2xl bg-gradient-to-br from-white to-emerald-50 border border-emerald-100 shadow-sm">
          <div className="absolute top-0 right-0 w-16 h-16 bg-emerald-100/40 rounded-full -translate-y-4 translate-x-4"></div>
          <div className="relative">
            <div className="w-9 h-9 rounded-lg bg-emerald-100 flex items-center justify-center mb-3">
              <svg className="w-5 h-5 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">Active SOWs</p>
            <p className="text-3xl font-bold text-gray-900 mt-1">{dashboard.total_active_sows}</p>
            {dashboard.current_month_currency_totals.length > 0 && (
              <div className="text-xs text-gray-400 mt-1">
                {dashboard.current_month_currency_totals.map(ct => (
                  <p key={ct.currency}>{formatMoney(ct.total_consumed, ct.currency)} this month</p>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Total Consumed (All Currencies) */}
        <div className="relative overflow-hidden p-5 rounded-2xl bg-gradient-to-br from-white to-amber-50 border border-amber-100 shadow-sm">
          <div className="absolute top-0 right-0 w-16 h-16 bg-amber-100/40 rounded-full -translate-y-4 translate-x-4"></div>
          <div className="relative">
            <div className="w-9 h-9 rounded-lg bg-amber-100 flex items-center justify-center mb-3">
              <svg className="w-5 h-5 text-amber-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
              </svg>
            </div>
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">Total Consumed</p>
            <div className="mt-1">
              {dashboard.currency_totals.map(ct => (
                <p key={ct.currency} className="text-2xl font-bold text-gray-900">
                  {formatMoney(ct.total_consumed, ct.currency)}
                </p>
              ))}
              {dashboard.currency_totals.length === 0 && (
                <p className="text-2xl font-bold text-gray-900">
                  {formatMoney(dashboard.total_consumed, primaryCurrency)}
                </p>
              )}
            </div>
            <p className="text-xs text-gray-400 mt-1">T&M + Fixed</p>
          </div>
        </div>

        {/* T&M Consumed Card */}
        <div className="relative overflow-hidden p-5 rounded-2xl bg-gradient-to-br from-white to-blue-50 border border-blue-100 shadow-sm">
          <div className="absolute top-0 right-0 w-16 h-16 bg-blue-100/40 rounded-full -translate-y-4 translate-x-4"></div>
          <div className="relative">
            <div className="w-9 h-9 rounded-lg bg-blue-100 flex items-center justify-center mb-3">
              <svg className="w-5 h-5 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">T&M Consumed</p>
            <div className="mt-1">
              {dashboard.tm_currency_totals.map(ct => (
                <p key={ct.currency} className="text-2xl font-bold text-gray-900">
                  {formatMoney(ct.total_consumed, ct.currency)}
                </p>
              ))}
              {dashboard.tm_currency_totals.length === 0 && (
                <p className="text-2xl font-bold text-gray-900">
                  {formatMoney(dashboard.tm_consumed, primaryCurrency)}
                </p>
              )}
            </div>
            <p className="text-xs text-gray-400 mt-1">Time & Materials</p>
          </div>
        </div>

        {/* Fixed Consumed vs Budget Card */}
        <div className="relative overflow-hidden p-5 rounded-2xl bg-gradient-to-br from-white to-violet-50 border border-violet-100 shadow-sm">
          <div className="absolute top-0 right-0 w-16 h-16 bg-violet-100/40 rounded-full -translate-y-4 translate-x-4"></div>
          <div className="relative">
            <div className="w-9 h-9 rounded-lg bg-violet-100 flex items-center justify-center mb-3">
              <svg className="w-5 h-5 text-violet-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">Fixed Consumed</p>
            <div className="mt-1">
              {dashboard.fixed_currency_totals.map(ct => (
                <div key={ct.currency} className="flex items-baseline gap-2">
                  <p className="text-2xl font-bold text-gray-900">
                    {formatMoney(ct.total_consumed, ct.currency)}
                  </p>
                  {ct.total_budget && (
                    <span className="text-sm text-gray-400">/ {formatMoney(ct.total_budget, ct.currency)}</span>
                  )}
                </div>
              ))}
              {dashboard.fixed_currency_totals.length === 0 && (
                <div className="flex items-baseline gap-2">
                  <p className="text-2xl font-bold text-gray-900">
                    {formatMoney(dashboard.fixed_consumed, primaryCurrency)}
                  </p>
                  {dashboard.fixed_budget && (
                    <span className="text-sm text-gray-400">/ {formatMoney(dashboard.fixed_budget, primaryCurrency)}</span>
                  )}
                </div>
              )}
            </div>
            {dashboard.fixed_currency_totals.length > 0 && dashboard.fixed_currency_totals[0].total_budget ? (() => {
              const consumed = parseFloat(dashboard.fixed_currency_totals[0].total_consumed)
              const budget = parseFloat(dashboard.fixed_currency_totals[0].total_budget || '0')
              const pct = ((consumed / budget) * 100).toFixed(1)
              return <p className="text-xs text-gray-400 mt-1">{pct}% of budget</p>
            })() : (
              <p className="text-xs text-gray-400 mt-1">No budget set</p>
            )}
          </div>
        </div>
      </div>

      {/* Alerts Section */}
      {alerts.length > 0 && (
        <div>
          <button onClick={() => toggleSection('alerts')} className="flex items-center gap-2 mb-3 group">
            <h2 className="text-lg font-semibold text-gray-900">Alerts</h2>
            <span className="text-xs text-gray-400 bg-gray-100 rounded-full px-2 py-0.5">{alerts.length}</span>
            <svg className={`w-4 h-4 text-gray-400 transition-transform ${collapsedSections.has('alerts') ? '-rotate-90' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" /></svg>
          </button>
          {!collapsedSections.has('alerts') && (
          <div className="space-y-2">
            {alerts.map((alert) => {
              const severity = getAlertSeverity(alert)
              const isWarning = severity === 'warning'
              return (
                <div
                  key={`${alert.sow_id}-${alert.alert_type}`}
                  className={`rounded-lg border px-4 py-3 ${
                    isWarning
                      ? 'bg-amber-50 border-amber-200 text-amber-800'
                      : 'bg-red-50 border-red-200 text-red-800'
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <p className="text-sm font-medium">
                        {alert.client_name} &mdash; {alert.project_name}
                      </p>
                      <p className="text-sm mt-0.5">
                        {alert.message}
                        {alert.sow_end_date && <span className="opacity-75"> (Ends: {formatFullDate(alert.sow_end_date)})</span>}
                      </p>
                    </div>
                    <span
                      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                        isWarning
                          ? 'bg-amber-100 text-amber-700'
                          : 'bg-red-100 text-red-700'
                      }`}
                    >
                      {alert.alert_type === 'EXPIRY_WARNING' ? 'Expiry' : alert.alert_type === 'LINE_BUDGET_THRESHOLD' ? 'Line Budget' : 'Budget'}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
          )}
        </div>
      )}

      {/* Status Changes */}
      {dashboard.status_changes && dashboard.status_changes.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Status Updates</h2>
          <div className="space-y-2">
            {dashboard.status_changes.map((sc, i) => (
              <div
                key={i}
                className={`rounded-lg border px-4 py-3 ${
                  sc.action === 'AutoClose' ? 'bg-gray-50 border-gray-200 text-gray-800' : 'bg-blue-50 border-blue-200 text-blue-800'
                }`}
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium">
                    {sc.project_name}
                  </p>
                  <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                    sc.action === 'AutoClose' ? 'bg-gray-100 text-gray-700' : 'bg-blue-100 text-blue-700'
                  }`}>
                    {sc.action === 'AutoClose' ? 'Closed' : 'Activated'}
                  </span>
                </div>
                <p className="text-xs mt-0.5">
                  {sc.action === 'AutoClose'
                    ? 'All SOWs closed — project auto-closed'
                    : 'SOW activated — project auto-activated'}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Client Consumption Donut */}
      {dashboard.clients.length > 0 && (() => {
        const COLORS = ['#818cf8', '#fbbf24', '#6ee7b7', '#fca5a5', '#a78bfa', '#f9a8d4', '#5eead4', '#fdba74']
        const toBase = (value: number, currency: string) => {
          const rate = exchangeRates[currency]
          if (!rate) return value
          const baseRate = exchangeRates[baseCurrency] || 1
          return (value * rate) / baseRate
        }
        const slices = dashboard.clients.map((c, i) => {
          const rawValue = parseFloat(c.total_consumed) || 0
          return {
            name: c.client_name,
            rawValue,
            value: toBase(rawValue, c.currency),
            color: COLORS[i % COLORS.length],
            currency: c.currency,
          }
        })
        const totalBaseValue = slices.reduce((sum, s) => sum + s.value, 0)

        const size = 180
        const strokeWidth = 32
        const radius = (size - strokeWidth) / 2
        const circumference = 2 * Math.PI * radius
        let cumulative = 0

        return (
          <div>
            <div className="flex items-center gap-2 mb-3">
              <h2 className="text-lg font-semibold text-gray-900">Client Consumption</h2>
              <a href="/settings" className="text-gray-400 hover:text-gray-600 transition-colors" title="Currency Settings">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </a>
            </div>
            <div className="rounded-2xl border border-indigo-100 bg-gradient-to-br from-white to-indigo-50/50 p-5 shadow-sm">
              <div className="flex items-center gap-8 flex-wrap">
                <div className="relative shrink-0" style={{ width: size + 12, height: size + 12, padding: 6 }}>
                  <svg width={size} height={size} className="-rotate-90" style={{ overflow: 'visible' }}>
                    {slices.map((slice, i) => {
                      const pct = totalBaseValue > 0 ? slice.value / totalBaseValue : 0
                      const offset = cumulative * circumference
                      const dash = pct * circumference
                      cumulative += pct
                      return (
                        <circle
                          key={i}
                          cx={size / 2}
                          cy={size / 2}
                          r={radius}
                          fill="none"
                          stroke={slice.color}
                          strokeWidth={donutFilter === slice.name ? strokeWidth + 6 : strokeWidth}
                          strokeDasharray={`${dash} ${circumference - dash}`}
                          strokeDashoffset={-offset}
                          className="cursor-pointer transition-all duration-200 hover:opacity-75"
                          style={{ filter: donutFilter === slice.name ? 'brightness(1.1)' : undefined }}
                          onMouseEnter={(e) => {
                            e.currentTarget.setAttribute('stroke-width', String(strokeWidth + 10))
                            const rect = (e.currentTarget.closest('.relative') as HTMLElement)?.getBoundingClientRect()
                            if (rect) {
                              setDonutTooltip({
                                x: e.clientX - rect.left,
                                y: e.clientY - rect.top - 55,
                                name: slice.name,
                                value: formatMoney(String(Math.round(slice.value)), baseCurrency),
                                pct: (pct * 100).toFixed(1),
                              })
                            }
                          }}
                          onMouseMove={(e) => {
                            const rect = (e.currentTarget.closest('.relative') as HTMLElement)?.getBoundingClientRect()
                            if (rect && donutTooltip) {
                              setDonutTooltip(prev => prev ? { ...prev, x: e.clientX - rect.left, y: e.clientY - rect.top - 55 } : null)
                            }
                          }}
                          onMouseLeave={(e) => {
                            e.currentTarget.setAttribute('stroke-width', String(donutFilter === slice.name ? strokeWidth + 6 : strokeWidth))
                            setDonutTooltip(null)
                          }}
                          onClick={() => setDonutFilter(donutFilter === slice.name ? null : slice.name)}
                        />
                      )
                    })}
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                    <span className="text-sm font-bold text-gray-900">{formatMoney(String(Math.round(totalBaseValue)), baseCurrency)}</span>
                    <span className="text-[10px] text-gray-400">Total ({baseCurrency})</span>
                  </div>
                  {donutTooltip && (
                    <div
                      className="absolute z-10 pointer-events-none bg-white border border-gray-200 text-gray-800 text-xs rounded-lg px-3 py-2 shadow-md whitespace-nowrap"
                      style={{ left: donutTooltip.x, top: donutTooltip.y - 10, transform: 'translateX(-50%)' }}
                    >
                      <p className="font-semibold">{donutTooltip.name}</p>
                      <p className="text-gray-500">{donutTooltip.value} ({donutTooltip.pct}%)</p>
                    </div>
                  )}
                </div>

                <div className="flex-1 grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-2">
                  {slices.map((slice, i) => {
                    const pct = totalBaseValue > 0 ? ((slice.value / totalBaseValue) * 100).toFixed(1) : '0'
                    return (
                      <div key={i} className="flex items-center gap-2">
                        <div className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: slice.color }}></div>
                        <div className="min-w-0">
                          <span className="text-sm text-gray-700 truncate block">{slice.name}</span>
                          <span className="text-xs text-gray-400">
                            {formatMoney(String(slice.rawValue), slice.currency)}
                            {slice.currency !== baseCurrency && ` ≈ ${formatMoney(String(Math.round(slice.value)), baseCurrency)}`}
                            {' '}({pct}%)
                          </span>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            </div>
          </div>
        )
      })()}

      {/* Client Breakdown */}
      <div>
        <div className="flex items-center gap-3 mb-3">
          <h2 className="text-lg font-semibold text-gray-900">Client Breakdown</h2>
          {donutFilter && (
            <button
              onClick={() => setDonutFilter(null)}
              className="inline-flex items-center gap-1 text-xs bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-full px-2.5 py-0.5 hover:bg-indigo-100 transition-colors"
            >
              {donutFilter} <span className="font-bold">&times;</span>
            </button>
          )}
        </div>
        <div className="space-y-4">
          {dashboard.clients.filter(c => !donutFilter || c.client_name === donutFilter).map((client, clientIdx) => {
            const isExpanded = expandedClients.has(client.client_id)
            const clientPercent = client.total_budget
              ? Math.min((parseFloat(client.total_consumed) / parseFloat(client.total_budget)) * 100, 100)
              : null
            const ACCENT_GRADIENTS = ['from-white to-indigo-50', 'from-white to-amber-50', 'from-white to-emerald-50', 'from-white to-rose-50', 'from-white to-sky-50', 'from-white to-violet-50']
            const ACCENT_BORDERS = ['border-indigo-100', 'border-amber-100', 'border-emerald-100', 'border-rose-100', 'border-sky-100', 'border-violet-100']
            const ACCENT_ICON_BG = ['bg-indigo-100', 'bg-amber-100', 'bg-emerald-100', 'bg-rose-100', 'bg-sky-100', 'bg-violet-100']
            const ACCENT_ICON_TEXT = ['text-indigo-600', 'text-amber-600', 'text-emerald-600', 'text-rose-600', 'text-sky-600', 'text-violet-600']
            const ACCENT_BAR = ['from-indigo-400 to-indigo-500', 'from-amber-400 to-amber-500', 'from-emerald-400 to-emerald-500', 'from-rose-400 to-rose-500', 'from-sky-400 to-sky-500', 'from-violet-400 to-violet-500']
            const idx = clientIdx % ACCENT_GRADIENTS.length
            return (
              <div
                key={client.client_id}
                className={`rounded-2xl border overflow-hidden transition-all duration-200 bg-gradient-to-br ${ACCENT_GRADIENTS[idx]} ${isExpanded ? `${ACCENT_BORDERS[idx]} shadow-md` : `${ACCENT_BORDERS[idx]} shadow-sm hover:shadow-md`}`}
              >
                <button
                  onClick={() => toggleClient(client.client_id)}
                  className="w-full flex items-center gap-4 px-5 py-4 text-left group transition-colors hover:bg-white/40"
                >
                  <div className={`w-10 h-10 rounded-xl ${ACCENT_ICON_BG[idx]} flex items-center justify-center shrink-0`}>
                    <span className={`font-bold text-sm ${ACCENT_ICON_TEXT[idx]}`}>{client.client_name.charAt(0)}</span>
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <p className="font-semibold text-gray-900 truncate">{client.client_name}</p>
                      <p className="text-sm font-semibold text-gray-900 ml-3 shrink-0">
                        {formatMoney(client.total_consumed, client.currency)}
                      </p>
                    </div>
                    <div className="flex items-center justify-between mt-1">
                      <p className="text-xs text-gray-500">
                        {client.projects.length} project{client.projects.length !== 1 ? 's' : ''}
                        {client.total_budget && ` · ${formatMoney(client.total_budget, client.currency)} budget`}
                      </p>
                      {clientPercent !== null && (
                        <span className={`text-xs font-medium ${clientPercent > 90 ? 'text-red-600' : clientPercent > 70 ? 'text-amber-600' : 'text-gray-500'}`}>
                          {clientPercent.toFixed(0)}%
                        </span>
                      )}
                    </div>
                    {clientPercent !== null && !isExpanded && (
                      <div className="h-1.5 rounded-full bg-gray-100 mt-2 overflow-hidden">
                        <div
                          className={`h-full rounded-full bg-gradient-to-r ${ACCENT_BAR[idx]} transition-all duration-500`}
                          style={{ width: `${clientPercent}%` }}
                        />
                      </div>
                    )}
                  </div>
                  <svg
                    className={`h-5 w-5 text-gray-300 group-hover:text-gray-500 transform transition-transform duration-200 shrink-0 ${isExpanded ? 'rotate-180' : ''}`}
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {isExpanded && (
                  <div className="border-t border-white/60 bg-white/50 px-5 py-4 space-y-5">
                    {client.projects.map((project) => {
                      const percent = project.percent_consumed
                        ? parseFloat(project.percent_consumed)
                        : null
                      return (
                        <div key={project.project_id} className="bg-white rounded-xl border border-surface-100 p-4 shadow-sm">
                          <div className="flex items-start justify-between mb-3">
                            <div>
                              <p className="text-sm font-semibold text-gray-900">
                                {project.project_name}
                              </p>
                              <p className="text-[11px] text-gray-400 mt-0.5 uppercase tracking-wider">
                                {project.project_type}
                              </p>
                            </div>
                            <div className="text-right">
                              <p className="text-sm font-bold text-gray-900">
                                {formatMoney(project.total_consumed, project.currency)}
                              </p>
                              {project.total_budget && (
                                <p className="text-[11px] text-gray-400">
                                  of {formatMoney(project.total_budget, project.currency)}
                                </p>
                              )}
                            </div>
                          </div>

                          {percent !== null && (
                            <div className="relative h-2.5 rounded-full bg-gray-100 overflow-hidden">
                              <div
                                className={`absolute inset-y-0 left-0 rounded-full transition-all duration-700 ${getProgressBarColor(project.run_rate_status)}`}
                                style={{ width: `${Math.min(percent, 100)}%` }}
                              />
                              <div className="absolute inset-0 flex items-center justify-end pr-2">
                                <span className="text-[9px] font-bold text-gray-600 drop-shadow-sm">{percent.toFixed(0)}%</span>
                              </div>
                            </div>
                          )}

                          <div className="mt-3 grid grid-cols-2 lg:grid-cols-4 gap-2">
                            <div className="rounded-lg bg-gray-50 px-3 py-2.5">
                              <p className="text-[10px] uppercase tracking-wider text-gray-400 font-medium">Monthly Burn</p>
                              <div className="flex items-center gap-1 mt-1">
                                <span className="text-sm font-bold text-gray-800">
                                  {formatMoney(project.monthly_burn_rate, project.currency)}
                                </span>
                                {project.burn_rate_trend && (
                                  <span className={`text-xs font-bold ${getBurnTrendColor(project.burn_rate_trend)}`}>
                                    {getBurnTrendIcon(project.burn_rate_trend)}
                                  </span>
                                )}
                              </div>
                              {project.prev_month_burn_rate && (
                                <p className="text-[10px] text-gray-400 mt-0.5">
                                  Prev: {formatMoney(project.prev_month_burn_rate, project.currency)}
                                </p>
                              )}
                            </div>

                            <div className="rounded-lg bg-gray-50 px-3 py-2.5">
                              <p className="text-[10px] uppercase tracking-wider text-gray-400 font-medium">Total Burn</p>
                              <p className="text-sm font-bold text-gray-800 mt-1">
                                {formatMoney(project.total_consumed, project.currency)}
                              </p>
                            </div>

                            <div className="rounded-lg bg-gray-50 px-3 py-2.5">
                              <p className="text-[10px] uppercase tracking-wider text-gray-400 font-medium">SOW End Date</p>
                              <p className="text-sm font-bold text-gray-800 mt-1">
                                {formatDate(project.sow_end_date)}
                              </p>
                            </div>

                            <div className="rounded-lg bg-gray-50 px-3 py-2.5">
                              <p className="text-[10px] uppercase tracking-wider text-gray-400 font-medium">Run Rate</p>
                              {project.run_rate_status ? (
                                <>
                                  <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-semibold border mt-1 ${getRunRateColor(project.run_rate_status)}`}>
                                    {getRunRateLabel(project.run_rate_status)}
                                  </span>
                                  {project.run_rate_status === 'WILL_EXHAUST_EARLY' && project.projected_overrun_date && (
                                    <p className="text-[10px] text-red-500 mt-0.5">
                                      by {formatDate(project.projected_overrun_date)}
                                    </p>
                                  )}
                                </>
                              ) : (
                                <p className="text-sm text-gray-400 mt-1">--</p>
                              )}
                            </div>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* Employee Utilization */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <button onClick={() => toggleSection('utilization')} className="flex items-center gap-2 group">
            <h2 className="text-lg font-semibold text-gray-900">Employee Utilization</h2>
            <svg className={`w-4 h-4 text-gray-400 transition-transform ${collapsedSections.has('utilization') ? '-rotate-90' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" /></svg>
          </button>
          {!collapsedSections.has('utilization') && (
            <input
              type="month"
              value={utilMonth}
              onChange={e => setUtilMonth(e.target.value)}
              className="input text-sm w-40"
            />
          )}
        </div>
        {!collapsedSections.has('utilization') && (
        utilLoading ? (
          <div className="rounded-xl border border-surface-100 bg-white p-8 text-center">
            <div className="inline-block w-5 h-5 border-2 border-gray-300 border-t-primary-600 rounded-full animate-spin"></div>
            <p className="text-sm text-gray-400 mt-2">Loading utilization...</p>
          </div>
        ) : utilization && utilization.employees.length > 0 ? (
          <div className="space-y-3">
            {(() => {
              // Group by project
              const projectMap = new Map<string, { client: string; employees: EmployeeUtil[]; totalHours: number }>()
              utilization.employees.forEach(emp => {
                const key = `${emp.client_name}|${emp.project_name}`
                if (!projectMap.has(key)) {
                  projectMap.set(key, { client: emp.client_name, employees: [], totalHours: 0 })
                }
                const group = projectMap.get(key)!
                group.employees.push(emp)
                group.totalHours += parseFloat(emp.hours_logged)
              })

              return Array.from(projectMap.entries()).map(([key, data]) => {
                const [client, project] = key.split('|')
                return (
                  <div key={key} className="rounded-xl border border-surface-100 overflow-hidden bg-white">
                    <div className="bg-gradient-to-r from-indigo-50 to-white px-4 py-3 border-b border-surface-100">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-semibold text-gray-900">{project}</p>
                          <p className="text-xs text-gray-500">{client}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-sm font-bold text-indigo-700">{data.totalHours.toFixed(1)} hrs</p>
                          <p className="text-xs text-gray-500">{data.employees.length} employee{data.employees.length !== 1 ? 's' : ''}</p>
                        </div>
                      </div>
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="bg-gray-50 border-b border-surface-100">
                            <th className="text-left px-4 py-2 font-medium text-gray-600 text-xs">Employee</th>
                            <th className="text-left px-4 py-2 font-medium text-gray-600 text-xs">Code</th>
                            <th className="text-right px-4 py-2 font-medium text-gray-600 text-xs">Month Hours</th>
                            <th className="text-right px-4 py-2 font-medium text-gray-600 text-xs">Month %</th>
                            <th className="text-right px-4 py-2 font-medium text-gray-600 text-xs">Overall Hours</th>
                            <th className="text-right px-4 py-2 font-medium text-gray-600 text-xs">Overall %</th>
                            <th className="px-4 py-2 w-32"></th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-surface-50">
                          {data.employees.map(emp => {
                            const pct = parseFloat(emp.utilization_pct)
                            const allEmp = utilizationAll?.employees.find(e => e.employee_id === emp.employee_id && e.project_name === emp.project_name)
                            const allPct = allEmp ? parseFloat(allEmp.utilization_pct) : null
                            return (
                              <tr key={`${emp.employee_id}-${emp.project_name}`} className="hover:bg-gray-50/50">
                                <td className="px-4 py-2 font-medium text-gray-900">{emp.employee_name}</td>
                                <td className="px-4 py-2 text-gray-500 font-mono text-xs">{emp.emp_code}</td>
                                <td className="px-4 py-2 text-right font-mono">{parseFloat(emp.hours_logged).toFixed(1)}</td>
                                <td className={`px-4 py-2 text-right font-bold ${getUtilTextColor(pct)}`}>{pct.toFixed(1)}%</td>
                                <td className="px-4 py-2 text-right font-mono text-gray-500">{allEmp ? parseFloat(allEmp.hours_logged).toFixed(1) : '--'}</td>
                                <td className={`px-4 py-2 text-right font-bold ${allPct !== null ? getUtilTextColor(allPct) : 'text-gray-400'}`}>{allPct !== null ? `${allPct.toFixed(1)}%` : '--'}</td>
                                <td className="px-4 py-2">
                                  <div className="w-full bg-gray-100 rounded-full h-2">
                                    <div
                                      className={`h-2 rounded-full ${getUtilColor(pct)}`}
                                      style={{ width: `${Math.min(pct, 120)}%` }}
                                    />
                                  </div>
                                </td>
                              </tr>
                            )
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )
              })
            })()}
          </div>
        ) : (
          <div className="rounded-xl border border-surface-100 bg-white p-8 text-center text-gray-400">
            No utilization data for this period
          </div>
        )
        )}
      </div>

      {/* AI Insights */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <button onClick={() => toggleSection('aiInsights')} className="flex items-center gap-2 group">
            <h2 className="text-lg font-semibold text-gray-900">AI Insights</h2>
            <svg className={`w-4 h-4 text-gray-400 transition-transform ${collapsedSections.has('aiInsights') ? '-rotate-90' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" /></svg>
          </button>
          <Link to="/insights" className="text-xs font-medium text-primary-600 hover:text-primary-700 transition-colors">
            View All Insights &rarr;
          </Link>
        </div>
        {!collapsedSections.has('aiInsights') && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Anomalies */}
          <div className="rounded-xl border border-surface-100 bg-white p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Timesheet Anomalies</h3>
            {anomaliesLoading ? (
              <div className="flex flex-col items-center py-6">
                <div className="w-5 h-5 border-2 border-gray-300 border-t-primary-600 rounded-full animate-spin"></div>
                <p className="text-xs text-gray-400 mt-2">Analyzing timesheets...</p>
              </div>
            ) : anomalies.length > 0 ? (
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {anomalies.map((a, i) => (
                  <div
                    key={i}
                    className={`rounded-lg border px-3 py-2 text-sm ${
                      a.severity === 'critical'
                        ? 'bg-red-50 border-red-200 text-red-800'
                        : 'bg-amber-50 border-amber-200 text-amber-800'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="flex-1">{a.message}</p>
                      <span className={`shrink-0 text-[10px] px-1.5 py-0.5 rounded-full font-medium ${
                        a.severity === 'critical' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-700'
                      }`}>
                        {a.severity === 'critical' ? 'Critical' : 'Warning'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-400 text-center py-6">No anomalies detected</p>
            )}
          </div>

          {/* Forecast Chat */}
          <div className="rounded-xl border border-surface-100 bg-white p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Smart Assistant</h3>
            <div className="flex gap-2 mb-3">
              <input
                type="text"
                value={forecastQ}
                onChange={e => setForecastQ(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && askForecast()}
                placeholder="Ask about budget or forecast..."
                className="input flex-1 text-sm"
              />
              <button
                onClick={askForecast}
                disabled={forecastLoading || !forecastQ.trim()}
                className="btn-primary text-sm px-4 disabled:opacity-50"
              >
                {forecastLoading ? '...' : 'Ask'}
              </button>
            </div>
            {forecastAnswer && (
              <div className="rounded-lg bg-gray-50 border border-surface-100 px-4 py-3 text-sm text-gray-700 whitespace-pre-wrap">
                {forecastAnswer}
              </div>
            )}
            {!forecastAnswer && !forecastLoading && (
              <div className="text-xs text-gray-400 text-center py-4 space-y-1">
                <p>Try asking about:</p>
                <p className="text-gray-500">Budget: "When will Project X exhaust its budget?"</p>
                <p className="text-gray-500">Hours: "How many hours has Y logged?"</p>
                <p className="text-gray-500">Caps: "Who is close to their SOW cap?"</p>
                <p className="text-gray-500">Risk: "Which projects are at risk of overrun?"</p>
              </div>
            )}
          </div>
        </div>
        )}
      </div>
    </div>
  )
}
