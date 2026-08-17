import { useState, useEffect, useRef } from 'react'
import api from '../../api/client'

interface RiskScore {
  project_id: string
  project_name: string
  client_id: string
  client_name: string
  currency: string
  risk_score: number
  reasons: string[]
  budget: number | null
  consumed: number
  monthly_burn: number
  sow_end_date: string | null
}

interface RebalanceSuggestion {
  type: string
  message: string
  from_employee: string
  from_util_pct: number
  to_employee: string
  to_util_pct: number
}

interface RenewalPrediction {
  sow_id: string
  sow_number: string
  project_name: string
  client_name: string
  sow_end_date: string
  days_remaining: number
  budget: number
  consumed: number
  monthly_burn: number
  reason: string
  urgency: string
}

interface MonthlyDigest {
  month: string
  generated_at: string
  summary: string
  currency: string
  metrics: {
    active_projects: number
    this_month_consumption: number
    prev_month_consumption: number
    consumption_change_pct: number
  }
  high_risk_projects: RiskScore[]
  upcoming_renewals: RenewalPrediction[]
  anomalies_count: number
  rebalance_suggestions: RebalanceSuggestion[]
}

const CURRENCY_SYMBOLS: Record<string, string> = {
  USD: '$', EUR: '€', GBP: '£', INR: '₹',
}

function formatMoney(value: number, currency?: string): string {
  const sym = CURRENCY_SYMBOLS[currency || 'USD'] || currency || '$'
  return sym + value.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
}

function getRiskColor(score: number): string {
  if (score >= 8) return 'bg-red-500'
  if (score >= 6) return 'bg-amber-500'
  if (score >= 4) return 'bg-yellow-400'
  return 'bg-green-500'
}

function getRiskBadge(score: number): string {
  if (score >= 8) return 'bg-red-50 text-red-700 ring-1 ring-inset ring-red-600/10'
  if (score >= 6) return 'bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-600/10'
  if (score >= 4) return 'bg-yellow-50 text-yellow-700 ring-1 ring-inset ring-yellow-600/10'
  return 'bg-green-50 text-green-700 ring-1 ring-inset ring-green-600/10'
}

function getUrgencyBadge(urgency: string): string {
  if (urgency === 'high') return 'bg-red-50 text-red-700 ring-1 ring-inset ring-red-600/10'
  if (urgency === 'medium') return 'bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-600/10'
  return 'bg-blue-50 text-blue-700 ring-1 ring-inset ring-blue-600/10'
}

const cache: {
  riskScores: RiskScore[]
  rebalance: RebalanceSuggestion[]
  renewals: RenewalPrediction[]
  digest: MonthlyDigest | null
  clients: { id: string; name: string }[]
} = { riskScores: [], rebalance: [], renewals: [], digest: null, clients: [] }

export function clearInsightsCache() {
  cache.riskScores = []
  cache.rebalance = []
  cache.renewals = []
  cache.digest = null
  cache.clients = []
}

export default function InsightsPage() {
  const [activeTab, setActiveTab] = useState<'digest' | 'risk' | 'rebalance' | 'renewals' | 'report'>('digest')
  const [riskScores, setRiskScores] = useState<RiskScore[]>(cache.riskScores)
  const [rebalance, setRebalance] = useState<RebalanceSuggestion[]>(cache.rebalance)
  const [renewals, setRenewals] = useState<RenewalPrediction[]>(cache.renewals)
  const [digest, setDigest] = useState<MonthlyDigest | null>(cache.digest)
  const [reportQuery, setReportQuery] = useState('')
  const [reportResult, setReportResult] = useState<string | null>(null)
  const [loading, setLoading] = useState<Record<string, boolean>>({})
  const [clients, setClients] = useState<{ id: string; name: string }[]>(cache.clients)

  useEffect(() => {
    if (cache.clients.length > 0) return
    api.get('/clients').then(r => { cache.clients = r.data; setClients(r.data) }).catch(() => {})
  }, [])

  const loadingRef = useRef<Record<string, boolean>>({})

  async function loadTab(tab: string, force = false) {
    if (!force) {
      if (tab === 'digest' && cache.digest) return
      if (tab === 'risk' && cache.riskScores.length > 0) return
      if (tab === 'rebalance' && cache.rebalance.length > 0) return
      if (tab === 'renewals' && cache.renewals.length > 0) return
    }
    if (loadingRef.current[tab]) return
    loadingRef.current[tab] = true
    setLoading(prev => ({ ...prev, [tab]: true }))
    try {
      if (tab === 'risk') {
        const res = await api.get<RiskScore[]>('/insights/risk-scores')
        cache.riskScores = res.data
        setRiskScores(res.data)
      } else if (tab === 'rebalance') {
        const res = await api.get<RebalanceSuggestion[]>('/insights/rebalance')
        cache.rebalance = res.data
        setRebalance(res.data)
      } else if (tab === 'renewals') {
        const res = await api.get<RenewalPrediction[]>('/insights/renewal-predictions')
        cache.renewals = res.data
        setRenewals(res.data)
      } else if (tab === 'digest') {
        const res = await api.get<MonthlyDigest>('/insights/monthly-digest')
        cache.digest = res.data
        setDigest(res.data)
      }
    } catch {
      // silently fail
    } finally {
      loadingRef.current[tab] = false
      setLoading(prev => ({ ...prev, [tab]: false }))
    }
  }

  useEffect(() => {
    loadTab(activeTab)
  }, [activeTab])

  async function generateReport() {
    if (!reportQuery.trim()) return
    setLoading(prev => ({ ...prev, report: true }))
    setReportResult(null)
    try {
      const res = await api.post<{ report: string }>('/insights/client-report', { client_name: reportQuery })
      setReportResult(res.data.report)
    } catch {
      setReportResult('Failed to generate report. Please try again.')
    } finally {
      setLoading(prev => ({ ...prev, report: false }))
    }
  }

  const tabs = [
    { key: 'digest', label: 'Monthly Digest' },
    { key: 'risk', label: 'Risk Scores' },
    { key: 'rebalance', label: 'Rebalance' },
    { key: 'renewals', label: 'SOW Renewals' },
    { key: 'report', label: 'Client Report' },
  ]

  return (
    <div className="max-w-5xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">AI Insights</h1>
        <p className="text-sm text-gray-500 mt-1">AI-powered analytics, predictions, and recommendations</p>
      </div>

      {/* Tabs */}
      <div className="flex items-center justify-between mb-6 border-b border-surface-100">
        <div className="flex gap-1 overflow-x-auto">
          {tabs.map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key as any)}
              className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-colors whitespace-nowrap ${
                activeTab === tab.key
                  ? 'border-primary-500 text-primary-700'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <button
          onClick={() => loadTab(activeTab, true)}
          disabled={loading[activeTab]}
          className="flex items-center gap-1.5 text-xs font-medium text-gray-500 hover:text-primary-600 transition-colors disabled:opacity-50 pb-2"
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" /></svg>
          Refresh
        </button>
      </div>

      {/* Monthly Digest */}
      {activeTab === 'digest' && (
        <div>
          {loading.digest ? (
            <div className="card p-12 text-center">
              <div className="inline-block w-6 h-6 border-2 border-gray-300 border-t-primary-600 rounded-full animate-spin"></div>
              <p className="text-sm text-gray-400 mt-3">Generating monthly digest...</p>
            </div>
          ) : digest ? (
            <div className="space-y-5">
              {/* Metrics row */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="card p-4">
                  <p className="text-xs font-medium text-gray-500 uppercase">Active Projects</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">{digest.metrics.active_projects}</p>
                </div>
                <div className="card p-4">
                  <p className="text-xs font-medium text-gray-500 uppercase">This Month</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">{formatMoney(digest.metrics.this_month_consumption, digest.currency)}</p>
                </div>
                <div className="card p-4">
                  <p className="text-xs font-medium text-gray-500 uppercase">vs Last Month</p>
                  <p className={`text-2xl font-bold mt-1 ${digest.metrics.consumption_change_pct > 0 ? 'text-red-600' : 'text-green-600'}`}>
                    {digest.metrics.consumption_change_pct > 0 ? '+' : ''}{digest.metrics.consumption_change_pct}%
                  </p>
                </div>
                <div className="card p-4">
                  <p className="text-xs font-medium text-gray-500 uppercase">Anomalies</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">{digest.anomalies_count}</p>
                </div>
              </div>

              {/* AI Summary */}
              {digest.summary && (
                <div className="card p-5">
                  <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                    <span className="w-5 h-5 rounded bg-primary-100 flex items-center justify-center">
                      <svg className="w-3 h-3 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                    </span>
                    AI Summary
                  </h3>
                  <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">{digest.summary}</p>
                </div>
              )}

              {/* High risk + renewals side by side */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {digest.high_risk_projects.length > 0 && (
                  <div className="card p-5">
                    <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">High Risk Projects</h3>
                    <div className="space-y-2">
                      {digest.high_risk_projects.map(p => (
                        <div key={p.project_id} className="rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-100 dark:border-red-800 px-3 py-2">
                          <div className="flex items-center justify-between">
                            <span className="text-sm font-medium text-gray-900 dark:text-gray-100">{p.project_name}</span>
                            <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${getRiskBadge(p.risk_score)}`}>
                              {p.risk_score}/10
                            </span>
                          </div>
                          {p.reasons && p.reasons.length > 0 && (
                            <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{p.reasons[0]}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {digest.upcoming_renewals.length > 0 && (
                  <div className="card p-5">
                    <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">Upcoming Renewals</h3>
                    <div className="space-y-2">
                      {digest.upcoming_renewals.map(r => (
                        <div key={r.sow_id} className="flex items-center justify-between rounded-lg bg-amber-50 dark:bg-amber-900/20 border border-amber-100 dark:border-amber-800 px-3 py-2">
                          <div>
                            <span className="text-sm font-medium text-gray-900 dark:text-gray-100">{r.project_name} <span className="text-gray-500 dark:text-gray-400">({r.client_name})</span></span>
                            <p className="text-xs text-gray-500 dark:text-gray-400">SOW #{r.sow_number} &middot; Ends {new Date(r.sow_end_date).toLocaleDateString()}</p>
                          </div>
                          <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${getUrgencyBadge(r.urgency)}`}>
                            {r.days_remaining}d left
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Rebalance suggestions */}
              {digest.rebalance_suggestions.length > 0 && (
                <div className="card p-5">
                  <h3 className="text-sm font-semibold text-gray-700 mb-3">Resource Suggestions</h3>
                  <div className="space-y-2">
                    {digest.rebalance_suggestions.map((s, i) => (
                      <div key={i} className="rounded-lg bg-blue-50 border border-blue-100 px-3 py-2 text-sm text-gray-700">
                        {s.message}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="card p-8 text-center text-gray-400">No digest data available</div>
          )}
        </div>
      )}

      {/* Risk Scores */}
      {activeTab === 'risk' && (
        <div>
          {loading.risk ? (
            <div className="card p-12 text-center">
              <div className="inline-block w-6 h-6 border-2 border-gray-300 border-t-primary-600 rounded-full animate-spin"></div>
              <p className="text-sm text-gray-400 mt-3">Computing risk scores...</p>
            </div>
          ) : riskScores.length > 0 ? (
            <div className="space-y-3">
              {riskScores.map(item => (
                <div key={item.project_id} className="card p-4">
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-3 flex-1 min-w-0">
                      <div className={`w-10 h-10 rounded-xl ${getRiskColor(item.risk_score)} flex items-center justify-center shrink-0`}>
                        <span className="text-white font-bold text-sm">{item.risk_score}</span>
                      </div>
                      <div className="min-w-0">
                        <p className="font-semibold text-gray-900 truncate">{item.project_name} <span className="text-xs font-normal text-gray-500">({item.client_name})</span></p>
                        <div className="flex flex-wrap gap-1 mt-1">
                          {item.reasons.map((r, i) => (
                            <span key={i} className={`text-[10px] px-2 py-0.5 rounded-full ${getRiskBadge(item.risk_score)}`}>{r}</span>
                          ))}
                        </div>
                      </div>
                    </div>
                    <div className="text-right text-xs text-gray-500 shrink-0">
                      {item.budget && <p>Budget: {formatMoney(item.budget, item.currency)}</p>}
                      <p>Consumed: {formatMoney(item.consumed, item.currency)}</p>
                      {item.monthly_burn > 0 && <p>Burn: {formatMoney(item.monthly_burn, item.currency)}/mo</p>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="card p-8 text-center text-gray-400">No active projects to score</div>
          )}
        </div>
      )}

      {/* Rebalance Suggestions */}
      {activeTab === 'rebalance' && (
        <div>
          {loading.rebalance ? (
            <div className="card p-12 text-center">
              <div className="inline-block w-6 h-6 border-2 border-gray-300 border-t-primary-600 rounded-full animate-spin"></div>
              <p className="text-sm text-gray-400 mt-3">Analyzing utilization patterns...</p>
            </div>
          ) : rebalance.length > 0 ? (
            <div className="space-y-3">
              {rebalance.map((item, i) => (
                <div key={i} className="card p-5">
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center shrink-0 mt-0.5">
                      <svg className="w-4 h-4 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
                      </svg>
                    </div>
                    <div className="flex-1">
                      <p className="text-sm text-gray-700">{item.message}</p>
                      <div className="flex gap-4 mt-2">
                        <span className="text-xs px-2 py-0.5 rounded-full bg-red-50 text-red-700">
                          {item.from_employee}: {item.from_util_pct}%
                        </span>
                        <span className="text-xs px-2 py-0.5 rounded-full bg-green-50 text-green-700">
                          {item.to_employee}: {item.to_util_pct}%
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="card p-8 text-center text-gray-400">
              <p className="font-medium">All balanced</p>
              <p className="text-xs mt-1">No rebalancing suggestions at this time</p>
            </div>
          )}
        </div>
      )}

      {/* SOW Renewal Predictions */}
      {activeTab === 'renewals' && (
        <div>
          {loading.renewals ? (
            <div className="card p-12 text-center">
              <div className="inline-block w-6 h-6 border-2 border-gray-300 border-t-primary-600 rounded-full animate-spin"></div>
              <p className="text-sm text-gray-400 mt-3">Predicting renewals...</p>
            </div>
          ) : renewals.length > 0 ? (
            <div className="card overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 border-b border-surface-100">
                    <th className="text-left px-4 py-3 font-medium text-gray-600">Project</th>
                    <th className="text-left px-4 py-3 font-medium text-gray-600">Client</th>
                    <th className="text-left px-4 py-3 font-medium text-gray-600">SOW #</th>
                    <th className="text-left px-4 py-3 font-medium text-gray-600">Reason</th>
                    <th className="text-right px-4 py-3 font-medium text-gray-600">Days Left</th>
                    <th className="text-right px-4 py-3 font-medium text-gray-600">Budget Used</th>
                    <th className="text-center px-4 py-3 font-medium text-gray-600">Urgency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-50">
                  {renewals.map(r => (
                    <tr key={r.sow_id} className="hover:bg-gray-50/50">
                      <td className="px-4 py-3 font-medium text-gray-900">{r.project_name}</td>
                      <td className="px-4 py-3 text-gray-600">{r.client_name}</td>
                      <td className="px-4 py-3 text-gray-600">#{r.sow_number}</td>
                      <td className="px-4 py-3 text-gray-600 text-xs">{r.reason}</td>
                      <td className="px-4 py-3 text-right font-mono">{r.days_remaining}</td>
                      <td className="px-4 py-3 text-right font-mono text-xs">
                        {r.budget > 0 ? `${((r.consumed / r.budget) * 100).toFixed(0)}%` : '--'}
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-semibold ${getUrgencyBadge(r.urgency)}`}>
                          {r.urgency}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="card p-8 text-center text-gray-400">
              <p className="font-medium">No renewals predicted</p>
              <p className="text-xs mt-1">All SOWs are within safe timelines</p>
            </div>
          )}
        </div>
      )}

      {/* Client Report Generator */}
      {activeTab === 'report' && (
        <div className="space-y-4">
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Generate Client Report</h3>
            <p className="text-xs text-gray-500 mb-3">Select a client to generate an AI-powered executive summary</p>
            <div className="flex gap-2">
              <select
                value={reportQuery}
                onChange={e => setReportQuery(e.target.value)}
                className="input flex-1 text-sm"
              >
                <option value="">Select a client...</option>
                {clients.map(c => (
                  <option key={c.id} value={c.name}>{c.name}</option>
                ))}
              </select>
              <button
                onClick={generateReport}
                disabled={loading.report || !reportQuery.trim()}
                className="btn-primary text-sm px-5 disabled:opacity-50"
              >
                {loading.report ? 'Generating...' : 'Generate'}
              </button>
            </div>
          </div>

          {reportResult && (
            <div className="card p-5">
              <h3 className="text-sm font-semibold text-gray-700 mb-3">Report: {reportQuery}</h3>
              <div className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed bg-gray-50 rounded-lg p-4 border border-surface-100">
                {reportResult}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
