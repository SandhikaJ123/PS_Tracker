import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../api/client'
import type { SOW, SOWLine, SOWWithLines, Project } from '../../types'
import { useAuth } from '../../auth/AuthContext'
import { useToast } from '../../components/ToastContext'
import AuditHistory from '../../components/AuditHistory'

interface SOWForm {
  project_id: string
  sow_number: string
  effective_from: string
  effective_to: string
  total_budget_amount: string
  currency: string
}

interface LineForm {
  role_name: string
  person_name: string
  delivery_type: string
  rate: string
  rate_unit: string
  cap_hours: string
  cap_amount: string
  effective_from: string
  effective_to: string
}

const emptySOWForm: SOWForm = {
  project_id: '',
  sow_number: '',
  effective_from: '',
  effective_to: '',
  total_budget_amount: '',
  currency: 'USD',
}

const emptyLineForm: LineForm = {
  role_name: '',
  person_name: '',
  delivery_type: 'OFFSHORE',
  rate: '',
  rate_unit: 'HOUR',
  cap_hours: '',
  cap_amount: '',
  effective_from: '',
  effective_to: '',
}

export default function SOWsPage() {
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [editingSOWId, setEditingSOWId] = useState<string | null>(null)
  const [selectedSOW, setSelectedSOW] = useState<SOWWithLines | null>(null)
  const [showLineModal, setShowLineModal] = useState(false)
  const [sowForm, setSOWForm] = useState<SOWForm>(emptySOWForm)
  const [sowFile, setSowFile] = useState<File | null>(null)
  const [lineForm, setLineForm] = useState<LineForm>(emptyLineForm)
  const [editingLineId, setEditingLineId] = useState<string | null>(null)
  const [projectFilter, setProjectFilter] = useState<string>('')
  const [sowSearch, setSowSearch] = useState<string>('')
  const [detailTab, setDetailTab] = useState<'details' | 'history'>('details')
  const { user } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const { data: sows = [], isLoading } = useQuery<SOW[]>({
    queryKey: ['sows', projectFilter],
    queryFn: () => api.get('/sows', { params: { project_id: projectFilter || undefined } }).then(r => r.data),
  })

  const { data: projects = [] } = useQuery<Project[]>({
    queryKey: ['projects'],
    queryFn: () => api.get('/projects').then(r => r.data),
  })

  const createSOWMutation = useMutation({
    mutationFn: async (data: SOWForm) => {
      const res = await api.post('/sows', {
        ...data,
        total_budget_amount: data.total_budget_amount || null,
      })
      if (sowFile) {
        const formData = new FormData()
        formData.append('file', sowFile)
        await api.post(`/sows/${res.data.id}/upload-document`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      }
      return res
    },
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['sows'] }); setShowCreateModal(false); setEditingSOWId(null); setSOWForm(emptySOWForm); setSowFile(null) },
  })

  const updateSOWMutation = useMutation({
    mutationFn: ({ sowId, data }: { sowId: string; data: SOWForm }) => api.put(`/sows/${sowId}`, {
      ...data,
      total_budget_amount: data.total_budget_amount || null,
    }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['sows'] }); setShowCreateModal(false); setEditingSOWId(null); setSOWForm(emptySOWForm); if (selectedSOW) loadSOWDetail(selectedSOW.id) },
  })

  const activateMutation = useMutation({
    mutationFn: (sowId: string) => api.post(`/sows/${sowId}/activate`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sows'] })
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      if (selectedSOW) loadSOWDetail(selectedSOW.id)
      showToast('SOW activated', 'success')
    },
  })

  const closeMutation = useMutation({
    mutationFn: (sowId: string) => api.post(`/sows/${sowId}/close`),
    onSuccess: async (res) => {
      queryClient.invalidateQueries({ queryKey: ['sows'] })
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      if (selectedSOW) loadSOWDetail(selectedSOW.id)
      const projectId = res.data.project_id
      const project = projects.find(p => p.id === projectId)
      const projRes = await api.get(`/projects/${projectId}`)
      if (projRes.data.status === 'CLOSED') {
        showToast(`Project '${project?.name || projRes.data.name}' auto-closed (all SOWs closed)`, 'info')
      } else {
        showToast('SOW closed', 'success')
      }
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (sowId: string) => api.delete(`/sows/${sowId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sows'] })
      setSelectedSOW(null)
      showToast('SOW deleted', 'success')
    },
  })

  const amendMutation = useMutation({
    mutationFn: ({ sowId, data }: { sowId: string; data: SOWForm }) => api.post(`/sows/${sowId}/amend`, {
      ...data,
      total_budget_amount: data.total_budget_amount || null,
    }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['sows'] }); setShowCreateModal(false); setSOWForm(emptySOWForm) },
  })

  const createLineMutation = useMutation({
    mutationFn: ({ sowId, data }: { sowId: string; data: LineForm }) => api.post(`/sows/${sowId}/lines`, {
      ...data,
      person_name: data.person_name || null,
      rate: data.rate,
      cap_hours: data.cap_hours || null,
      cap_amount: data.cap_amount || null,
      effective_from: data.effective_from || null,
      effective_to: data.effective_to || null,
    }),
    onSuccess: () => { if (selectedSOW) loadSOWDetail(selectedSOW.id); setShowLineModal(false); setLineForm(emptyLineForm) },
  })

  const updateLineMutation = useMutation({
    mutationFn: ({ sowId, lineId, data }: { sowId: string; lineId: string; data: LineForm }) =>
      api.put(`/sows/${sowId}/lines/${lineId}`, {
        ...data,
        person_name: data.person_name || null,
        rate: data.rate,
        cap_hours: data.cap_hours || null,
        cap_amount: data.cap_amount || null,
        effective_from: data.effective_from || null,
        effective_to: data.effective_to || null,
      }),
    onSuccess: () => { if (selectedSOW) loadSOWDetail(selectedSOW.id); setShowLineModal(false); setLineForm(emptyLineForm); setEditingLineId(null) },
  })

  const deleteLineMutation = useMutation({
    mutationFn: ({ sowId, lineId }: { sowId: string; lineId: string }) => api.delete(`/sows/${sowId}/lines/${lineId}`),
    onSuccess: () => { if (selectedSOW) loadSOWDetail(selectedSOW.id) },
  })

  const uploadDocMutation = useMutation({
    mutationFn: ({ sowId, file }: { sowId: string; file: File }) => {
      const formData = new FormData()
      formData.append('file', file)
      return api.post(`/sows/${sowId}/upload-document`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    },
    onSuccess: () => { if (selectedSOW) loadSOWDetail(selectedSOW.id) },
  })

  const extractMutation = useMutation({
    mutationFn: (sowId: string) => api.post(`/sows/${sowId}/extract`),
    onSuccess: () => { if (selectedSOW) loadSOWDetail(selectedSOW.id) },
  })

  const loadSOWDetail = async (sowId: string) => {
    const res = await api.get(`/sows/${sowId}`)
    setSelectedSOW(res.data)
  }

  const openLineCreate = () => { setEditingLineId(null); setLineForm(emptyLineForm); createLineMutation.reset(); updateLineMutation.reset(); setShowLineModal(true) }
  const openLineEdit = (line: SOWLine) => {
    setEditingLineId(line.id)
    createLineMutation.reset()
    updateLineMutation.reset()
    setLineForm({
      role_name: line.role_name,
      person_name: line.person_name || '',
      delivery_type: line.delivery_type,
      rate: line.rate,
      rate_unit: line.rate_unit,
      cap_hours: line.cap_hours || '',
      cap_amount: line.cap_amount || '',
      effective_from: line.effective_from || '',
      effective_to: line.effective_to || '',
    })
    setShowLineModal(true)
  }

  const handleLineSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedSOW) return
    if (editingLineId) {
      updateLineMutation.mutate({ sowId: selectedSOW.id, lineId: editingLineId, data: lineForm })
    } else {
      createLineMutation.mutate({ sowId: selectedSOW.id, data: lineForm })
    }
  }

  const handleSOWSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (editingSOWId) {
      updateSOWMutation.mutate({ sowId: editingSOWId, data: sowForm })
    } else {
      createSOWMutation.mutate(sowForm)
    }
  }

  const getProjectName = (projectId: string) => projects.find(p => p.id === projectId)?.name || projectId

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Statements of Work</h2>
          <p className="text-sm text-gray-500 mt-1">{sows.length} SOWs</p>
        </div>
        <button onClick={() => { setEditingSOWId(null); setSOWForm(emptySOWForm); setShowCreateModal(true) }} className="btn-primary text-sm">+ New SOW</button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* SOW List */}
        <div className="lg:col-span-1">
          <div className="space-y-1.5 mb-2">
            <select
              value={projectFilter}
              onChange={(e) => { setProjectFilter(e.target.value); setSelectedSOW(null); setDetailTab('details') }}
              className="input w-full text-xs py-1.5 px-2"
            >
              <option value="">All Projects</option>
              {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <input
              type="text"
              placeholder="Search SOW..."
              value={sowSearch}
              onChange={(e) => setSowSearch(e.target.value)}
              className="input w-full text-xs py-1.5 px-2"
            />
          </div>
          <div className="max-h-[calc(100vh-300px)] overflow-y-auto">
          {isLoading ? (
            <div className="space-y-1.5 animate-pulse">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="rounded-lg border border-surface-100 bg-white px-3 py-2">
                  <div className="h-3.5 w-16 bg-surface-100 rounded mb-1.5"></div>
                  <div className="h-3 w-24 bg-surface-100 rounded mb-1"></div>
                  <div className="h-2.5 w-32 bg-surface-100 rounded"></div>
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-1.5">
              {sows.filter(sow => {
                if (!sowSearch) return true
                const q = sowSearch.toLowerCase()
                return sow.sow_number.toLowerCase().includes(q) || getProjectName(sow.project_id).toLowerCase().includes(q)
              }).map(sow => (
                <div
                  key={sow.id}
                  onClick={() => loadSOWDetail(sow.id)}
                  className={`rounded-lg border px-3 py-2 cursor-pointer transition-all hover:shadow-sm ${selectedSOW?.id === sow.id ? 'border-primary-500 bg-primary-50/30' : 'bg-white border-surface-100'}`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-gray-900">{sow.sow_number}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${
                      sow.status === 'ACTIVE' ? 'bg-green-50 text-green-700' :
                      sow.status === 'DRAFT' ? 'bg-yellow-50 text-yellow-700' : 'bg-gray-100 text-gray-600'
                    }`}>{sow.status}</span>
                  </div>
                  <p className="text-[11px] text-gray-500 truncate">{getProjectName(sow.project_id)}</p>
                  <div className="flex items-center justify-between">
                    <p className="text-[10px] text-gray-400">{sow.effective_from} — {sow.effective_to}</p>
                    {sow.status === 'ACTIVE' && (() => {
                      const days = Math.ceil((new Date(sow.effective_to).getTime() - Date.now()) / 86400000)
                      if (days < 0) return <span className="text-[10px] font-medium text-red-600">Expired</span>
                      if (days <= 30) return <span className={`text-[10px] font-medium ${days <= 7 ? 'text-red-600' : 'text-amber-600'}`}>{days}d left</span>
                      return null
                    })()}
                  </div>
                </div>
              ))}
              {sows.length === 0 && <div className="card p-8 text-center text-gray-400">No SOWs found</div>}
            </div>
          )}
          </div>
        </div>

        {/* SOW Detail */}
        <div className="lg:col-span-3">
          {selectedSOW ? (
            <div className="card p-6">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h3 className="text-lg font-bold text-gray-900">{selectedSOW.sow_number}</h3>
                  <p className="text-sm text-gray-500 flex items-center gap-3">
                    <span>{getProjectName(selectedSOW.project_id)}</span>
                    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                      selectedSOW.status === 'ACTIVE' ? 'bg-green-50 text-green-700' :
                      selectedSOW.status === 'DRAFT' ? 'bg-yellow-50 text-yellow-700' : 'bg-gray-100 text-gray-600'
                    }`}>{selectedSOW.status}</span>
                    <span className="text-gray-400">|</span>
                    <span>{selectedSOW.effective_from} — {selectedSOW.effective_to}</span>
                    <span className="text-gray-400">|</span>
                    <span className="font-mono">{selectedSOW.total_budget_amount ? `${selectedSOW.currency} ${Number(selectedSOW.total_budget_amount).toLocaleString()}` : 'No budget'}</span>
                  </p>
                </div>
                <div className="flex gap-2">
                  {selectedSOW.status === 'DRAFT' && (
                    <>
                      <button
                        onClick={() => {
                          setEditingSOWId(selectedSOW.id)
                          setSOWForm({
                            project_id: selectedSOW.project_id,
                            sow_number: selectedSOW.sow_number,
                            effective_from: selectedSOW.effective_from,
                            effective_to: selectedSOW.effective_to,
                            total_budget_amount: selectedSOW.total_budget_amount || '',
                            currency: selectedSOW.currency,
                          })
                          setShowCreateModal(true)
                        }}
                        className="btn-secondary text-sm"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => activateMutation.mutate(selectedSOW.id)}
                        disabled={activateMutation.isPending || selectedSOW.lines.length === 0}
                        className="btn-primary text-sm disabled:opacity-50"
                      >
                        {activateMutation.isPending ? 'Activating...' : 'Activate'}
                      </button>
                      <button
                        onClick={() => { if (confirm('Delete this SOW? This cannot be undone.')) deleteMutation.mutate(selectedSOW.id) }}
                        disabled={deleteMutation.isPending}
                        className="text-sm px-3 py-1.5 rounded-md border border-red-200 text-red-600 hover:bg-red-50 disabled:opacity-50"
                      >
                        {deleteMutation.isPending ? 'Deleting...' : 'Delete'}
                      </button>
                    </>
                  )}
                  {selectedSOW.status === 'ACTIVE' && (
                    <>
                      <button
                        onClick={() => {
                          setEditingSOWId(selectedSOW.id)
                          setSOWForm({
                            project_id: selectedSOW.project_id,
                            sow_number: selectedSOW.sow_number,
                            effective_from: selectedSOW.effective_from,
                            effective_to: selectedSOW.effective_to,
                            total_budget_amount: selectedSOW.total_budget_amount || '',
                            currency: selectedSOW.currency,
                          })
                          setShowCreateModal(true)
                        }}
                        className="btn-secondary text-sm"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => {
                          setEditingSOWId(null)
                          setSOWForm({
                            project_id: selectedSOW.project_id,
                            sow_number: '',
                            effective_from: selectedSOW.effective_from,
                            effective_to: selectedSOW.effective_to,
                            total_budget_amount: selectedSOW.total_budget_amount || '',
                            currency: selectedSOW.currency,
                          })
                          setShowCreateModal(true)
                        }}
                        className="btn-secondary text-sm"
                      >
                        Amend
                      </button>
                     
                      <button
                        onClick={() => { if (confirm('Close this SOW? This cannot be undone.')) closeMutation.mutate(selectedSOW.id) }}
                        disabled={closeMutation.isPending}
                        className="text-sm px-3 py-1.5 rounded-md border border-red-200 text-red-600 hover:bg-red-50 disabled:opacity-50"
                      >
                        {closeMutation.isPending ? 'Closing...' : 'Close'}
                      </button>
                    </>
                  )}
                </div>
              </div>

              {activateMutation.isError && (
                <p className="text-red-600 text-sm mb-4">{(activateMutation.error as any)?.response?.data?.detail || 'Activation failed'}</p>
              )}
              {closeMutation.isError && (
                <p className="text-red-600 text-sm mb-4">{(closeMutation.error as any)?.response?.data?.detail || 'Close failed'}</p>
              )}
              {deleteMutation.isError && (
                <p className="text-red-600 text-sm mb-4">{(deleteMutation.error as any)?.response?.data?.detail || 'Delete failed'}</p>
              )}

              {/* Tabs */}
              {user?.role === 'ADMIN' && (
                <div className="flex gap-1 mb-6 border-b border-surface-100">
                  <button
                    onClick={() => setDetailTab('details')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${detailTab === 'details' ? 'border-primary-500 text-primary-700' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
                  >
                    Details
                  </button>
                  <button
                    onClick={() => setDetailTab('history')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${detailTab === 'history' ? 'border-primary-500 text-primary-700' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
                  >
                    History
                  </button>
                </div>
              )}

              {detailTab === 'history' && user?.role === 'ADMIN' ? (
                <AuditHistory entityType="SOW" entityId={selectedSOW.id} />
              ) : (
              <>
              {selectedSOW.supersedes_sow_id && (
                <p className="text-xs text-gray-500 mb-4"><span className="text-gray-400">Supersedes:</span> {selectedSOW.supersedes_sow_id}</p>
              )}

              {/* Document - compact row */}
              <div className="flex items-center gap-3 text-sm mb-4 py-2 px-3 rounded-lg bg-surface-50/50">
                <span className="text-gray-500 text-xs font-medium">Document:</span>
                {selectedSOW.document_filename ? (
                  <>
                    <span className="text-gray-700 text-xs truncate max-w-[250px]" title={selectedSOW.document_filename}>{selectedSOW.document_filename}</span>
                    {selectedSOW.status === 'DRAFT' && (
                      <>
                        <label className="text-primary-600 hover:text-primary-800 font-medium cursor-pointer text-xs">
                          Replace
                          <input type="file" className="hidden" accept=".pdf,.doc,.docx" onChange={e => { const f = e.target.files?.[0]; if (f) uploadDocMutation.mutate({ sowId: selectedSOW.id, file: f }) }} />
                        </label>
                        <button
                          onClick={() => extractMutation.mutate(selectedSOW.id)}
                          disabled={extractMutation.isPending}
                          className="text-xs font-medium text-primary-600 hover:text-primary-800 border border-primary-200 rounded px-2 py-0.5 disabled:opacity-50"
                        >
                          {extractMutation.isPending ? 'Extracting...' : 'Extract Lines'}
                        </button>
                      </>
                    )}
                  </>
                ) : (
                  <>
                    <label className="text-xs font-medium text-primary-600 hover:text-primary-800 cursor-pointer border border-primary-200 rounded px-2 py-0.5">
                      Upload
                      <input type="file" className="hidden" accept=".pdf,.doc,.docx" onChange={e => { const f = e.target.files?.[0]; if (f) uploadDocMutation.mutate({ sowId: selectedSOW.id, file: f }) }} />
                    </label>
                    <span className="text-xs text-gray-400">PDF or Word</span>
                  </>
                )}
                {uploadDocMutation.isPending && <span className="text-xs text-gray-500">Uploading...</span>}
                {extractMutation.isError && <span className="text-red-600 text-xs">{(extractMutation.error as any)?.response?.data?.detail || 'Failed'}</span>}
                {uploadDocMutation.isError && <span className="text-red-600 text-xs">{(uploadDocMutation.error as any)?.response?.data?.detail || 'Failed'}</span>}
              </div>

              {/* Line Items */}
              <div className="border-t border-surface-100 pt-4">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="font-semibold text-sm text-gray-900">Line Items</h4>
                  {(selectedSOW.status === 'DRAFT' || selectedSOW.status === 'ACTIVE') && (
                    <button onClick={openLineCreate} className="text-xs text-primary-600 hover:text-primary-800 font-medium border border-primary-200 rounded px-2 py-1">+ Add Line</button>
                  )}
                </div>
                {selectedSOW.lines.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-surface-200 bg-surface-50/80">
                          <th className="text-left px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Role</th>
                          <th className="text-left px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Person</th>
                          <th className="text-left px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Loc</th>
                          <th className="text-right px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Rate</th>
                          <th className="text-right px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Hrs</th>
                          <th className="text-right px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Amt</th>
                          <th className="text-left px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Start</th>
                          <th className="text-left px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">End</th>
                          {(selectedSOW.status === 'DRAFT' || selectedSOW.status === 'ACTIVE') && <th className="text-right px-2 py-2 font-semibold text-gray-600 uppercase tracking-wider text-xs">Actions</th>}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-surface-100">
                        {selectedSOW.lines.map(line => (
                          <tr key={line.id} className="hover:bg-surface-50/70 transition-colors">
                            <td className="px-2 py-1.5 text-left font-medium text-gray-900 text-xs">{line.role_name}</td>
                            <td className="px-2 py-1.5 text-left text-gray-600 text-xs">{line.person_name || '—'}</td>
                            <td className="px-2 py-1.5 text-left">
                              <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                                line.delivery_type === 'ONSHORE' ? 'bg-blue-100 text-blue-700' :
                                line.delivery_type === 'OFFSHORE' ? 'bg-orange-100 text-orange-700' : 'bg-teal-100 text-teal-700'
                              }`}>
                                {line.delivery_type === 'ONSHORE' ? 'ON' : line.delivery_type === 'OFFSHORE' ? 'OFF' : 'NEAR'}
                              </span>
                            </td>
                            <td className="px-2 py-1.5 text-right font-mono text-xs">{selectedSOW.currency === 'EUR' ? '€' : selectedSOW.currency === 'GBP' ? '£' : selectedSOW.currency === 'INR' ? '₹' : '$'}{line.rate}/{line.rate_unit === 'HOUR' ? 'hr' : line.rate_unit === 'MONTH' ? 'mth' : 'day'}</td>
                            <td className="px-2 py-1.5 text-right font-mono text-xs">{line.cap_hours ? Math.round(parseFloat(line.cap_hours)) : '—'}</td>
                            <td className="px-2 py-1.5 text-right font-mono text-xs">{line.cap_amount ? `${selectedSOW.currency === 'EUR' ? '€' : selectedSOW.currency === 'GBP' ? '£' : selectedSOW.currency === 'INR' ? '₹' : '$'}${Number(line.cap_amount).toLocaleString()}` : '—'}</td>
                            <td className="px-2 py-1.5 text-left text-gray-600 text-xs whitespace-nowrap">{line.effective_from || '—'}</td>
                            <td className="px-2 py-1.5 text-left text-gray-600 text-xs whitespace-nowrap">{line.effective_to || '—'}</td>
                            {(selectedSOW.status === 'DRAFT' || selectedSOW.status === 'ACTIVE') && (
                              <td className="px-2 py-1.5 text-right">
                                <span className="inline-flex items-center gap-1">
                                  <button onClick={() => openLineEdit(line)} className="p-1 rounded text-primary-600 hover:text-primary-800 hover:bg-primary-50" title="Edit">
                                    <svg xmlns="http://www.w3.org/2000/svg" className="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor"><path d="M13.586 3.586a2 2 0 112.828 2.828l-.793.793-2.828-2.828.793-.793zM11.379 5.793L3 14.172V17h2.828l8.38-8.379-2.83-2.828z" /></svg>
                                  </button>
                                  <button onClick={() => deleteLineMutation.mutate({ sowId: selectedSOW.id, lineId: line.id })} className="p-1 rounded text-red-500 hover:text-red-700 hover:bg-red-50" title="Delete">
                                    <svg xmlns="http://www.w3.org/2000/svg" className="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" /></svg>
                                  </button>
                                </span>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <p className="text-sm text-gray-400 mb-3">No line items yet</p>
                    {selectedSOW.status === 'DRAFT' && (
                      <button onClick={openLineCreate} className="btn-primary text-sm">+ Add Line Item</button>
                    )}
                  </div>
                )}
              </div>
              </>
              )}
            </div>
          ) : (
            <div className="card p-12 text-center text-gray-400">Select a SOW to view details</div>
          )}
        </div>
      </div>

      {/* Create/Amend SOW Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-white rounded-card shadow-modal p-7 w-full max-w-md animate-slide-up">
            <h3 className="text-lg font-bold text-gray-900 mb-5">
              {editingSOWId ? 'Edit SOW' : selectedSOW?.status === 'ACTIVE' ? 'Amend SOW' : 'New SOW'}
            </h3>
            <form onSubmit={selectedSOW?.status === 'ACTIVE' && !editingSOWId
              ? (e) => { e.preventDefault(); amendMutation.mutate({ sowId: selectedSOW.id, data: sowForm }) }
              : handleSOWSubmit
            } className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Project</label>
                <select value={sowForm.project_id} onChange={e => setSOWForm({ ...sowForm, project_id: e.target.value })} className="input" required disabled={!!editingSOWId && selectedSOW?.status === 'ACTIVE'}>
                  <option value="">Select project...</option>
                  {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">SOW Number</label>
                <input
                  type="text"
                  value={sowForm.sow_number}
                  onChange={e => setSOWForm({ ...sowForm, sow_number: e.target.value })}
                  className="input"
                  placeholder="Leave blank to auto-generate (SOW-PROJECT-001)"
                  disabled={!!editingSOWId && selectedSOW?.status === 'ACTIVE'}
                />
                <p className="text-xs text-gray-500 mt-1">Auto-generated if left blank</p>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Effective From</label>
                  <input type="date" value={sowForm.effective_from} onChange={e => setSOWForm({ ...sowForm, effective_from: e.target.value })} className="input" required disabled={!!editingSOWId && selectedSOW?.status === 'ACTIVE'} />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Effective To</label>
                  <input type="date" value={sowForm.effective_to} onChange={e => setSOWForm({ ...sowForm, effective_to: e.target.value })} className="input" required />
                </div>
              </div>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Total Budget</label>
                  <input type="number" step="0.01" value={sowForm.total_budget_amount} onChange={e => setSOWForm({ ...sowForm, total_budget_amount: e.target.value })} className="input" placeholder="Optional" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Currency</label>
                  <select value={sowForm.currency} onChange={e => setSOWForm({ ...sowForm, currency: e.target.value })} className="input">
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                    <option value="INR">INR</option>
                  </select>
                </div>
              </div>
              {(createSOWMutation.isError || amendMutation.isError) && (
                <p className="text-red-600 text-sm">{((createSOWMutation.error || amendMutation.error) as any)?.response?.data?.detail || 'Save failed'}</p>
              )}
              <div className="flex justify-end gap-3 pt-3">
                <button type="button" onClick={() => { setShowCreateModal(false); setSOWForm(emptySOWForm); setSowFile(null) }} className="btn-secondary text-sm">Cancel</button>
                <button type="submit" disabled={createSOWMutation.isPending || amendMutation.isPending} className="btn-primary text-sm disabled:opacity-50">
                  {(createSOWMutation.isPending || amendMutation.isPending) ? 'Saving...' : 'Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Line Item Modal */}
      {showLineModal && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-white rounded-card shadow-modal p-7 w-full max-w-md animate-slide-up">
            <h3 className="text-lg font-bold text-gray-900 mb-5">{editingLineId ? 'Edit Line Item' : 'Add Line Item'}</h3>
            <form onSubmit={handleLineSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Role</label>
                <input type="text" value={lineForm.role_name} onChange={e => setLineForm({ ...lineForm, role_name: e.target.value })} className="input" required placeholder="e.g. Sr. Developer" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Person Name</label>
                <input type="text" value={lineForm.person_name} onChange={e => setLineForm({ ...lineForm, person_name: e.target.value })} className="input" placeholder="Optional — name from SOW" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Location</label>
                  <select value={lineForm.delivery_type} onChange={e => setLineForm({ ...lineForm, delivery_type: e.target.value })} className="input">
                    <option value="ONSHORE">Onshore</option>
                    <option value="OFFSHORE">Offshore</option>
                    <option value="NEARSHORE">Nearshore</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Rate Unit</label>
                  <select value={lineForm.rate_unit} onChange={e => setLineForm({ ...lineForm, rate_unit: e.target.value })} className="input">
                    <option value="HOUR">Per Hour</option>
                    <option value="DAY">Per Day</option>
                    <option value="MONTH">Per Month</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Rate</label>
                <input type="number" step="0.01" value={lineForm.rate} onChange={e => setLineForm({ ...lineForm, rate: e.target.value })} className="input" required />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Cap Hours</label>
                  <input type="number" step="0.01" value={lineForm.cap_hours} onChange={e => setLineForm({ ...lineForm, cap_hours: e.target.value })} className="input" placeholder="Optional" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Cap Amount</label>
                  <input type="number" step="0.01" value={lineForm.cap_amount} onChange={e => setLineForm({ ...lineForm, cap_amount: e.target.value })} className="input" placeholder="Optional" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Start Date</label>
                  <input type="date" value={lineForm.effective_from} onChange={e => setLineForm({ ...lineForm, effective_from: e.target.value })} className="input" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">End Date</label>
                  <input type="date" value={lineForm.effective_to} onChange={e => setLineForm({ ...lineForm, effective_to: e.target.value })} className="input" />
                </div>
              </div>
              {(createLineMutation.isError || updateLineMutation.isError) && (
                <p className="text-red-600 text-sm">{((createLineMutation.error || updateLineMutation.error) as any)?.response?.data?.detail || 'Save failed'}</p>
              )}
              <div className="flex justify-end gap-3 pt-3">
                <button type="button" onClick={() => { setShowLineModal(false); setLineForm(emptyLineForm); setEditingLineId(null) }} className="btn-secondary text-sm">Cancel</button>
                <button type="submit" disabled={createLineMutation.isPending || updateLineMutation.isPending} className="btn-primary text-sm disabled:opacity-50">
                  {(createLineMutation.isPending || updateLineMutation.isPending) ? 'Saving...' : 'Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
