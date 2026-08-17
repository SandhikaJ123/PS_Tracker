import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../api/client'
import type { Client, TimesheetBatch, TimesheetBatchDetail } from '../../types'
import { useAuth } from '../../auth/AuthContext'
import AuditHistory from '../../components/AuditHistory'

interface MatchSuggestion {
  type: string
  match: string
  name: string
  confidence: string
}

export default function TimesheetsPage() {
  const [selectedBatch, setSelectedBatch] = useState<TimesheetBatchDetail | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [supersedeBatchId, setSupersedeBatchId] = useState<string>('')
  const [batchTab, setBatchTab] = useState<'rows' | 'history'>('rows')
  const [clientFilter, setClientFilter] = useState<string>('')
  const [suggestions, setSuggestions] = useState<Record<string, MatchSuggestion[]>>({})
  const [suggestingRow, setSuggestingRow] = useState<string | null>(null)
  const { user } = useAuth()
  const queryClient = useQueryClient()

  const fetchSuggestion = useCallback(async (rowId: string, empCode: string, projectCode: string) => {
    setSuggestingRow(rowId)
    try {
      const res = await api.get<MatchSuggestion[]>('/insights/suggest-match', {
        params: { emp_code: empCode, project_code: projectCode },
      })
      setSuggestions(prev => ({ ...prev, [rowId]: res.data }))
    } catch {
      setSuggestions(prev => ({ ...prev, [rowId]: [] }))
    } finally {
      setSuggestingRow(null)
    }
  }, [])

  const { data: clients = [] } = useQuery<Client[]>({
    queryKey: ['clients'],
    queryFn: () => api.get('/clients').then(r => r.data),
  })

  const { data: batches = [], isLoading } = useQuery<TimesheetBatch[]>({
    queryKey: ['timesheet-batches', clientFilter],
    queryFn: () => api.get('/timesheets/batches', { params: { client_id: clientFilter || undefined } }).then(r => r.data),
  })

  const uploadMutation = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error('No file selected')
      const formData = new FormData()
      formData.append('file', file)
      const params = supersedeBatchId ? `?supersedes_batch_id=${supersedeBatchId}` : ''
      return api.post(`/timesheets/upload${params}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    },
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['timesheet-batches'] })
      setSelectedBatch(res.data)
      setFile(null)
      setSupersedeBatchId('')
    },
  })

  const validateMutation = useMutation({
    mutationFn: (batchId: string) => api.post(`/timesheets/batches/${batchId}/validate`),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['timesheet-batches'] })
      setSelectedBatch(res.data)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (batchId: string) => api.delete(`/timesheets/batches/${batchId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timesheet-batches'] })
      setSelectedBatch(null)
    },
  })

  const commitMutation = useMutation({
    mutationFn: (batchId: string) => api.post(`/timesheets/batches/${batchId}/commit`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['timesheet-batches'] })
      if (selectedBatch) loadBatchDetail(selectedBatch.id)
    },
  })

  const loadBatchDetail = async (batchId: string) => {
    const res = await api.get(`/timesheets/batches/${batchId}`)
    setSelectedBatch(res.data)
  }

  const downloadTemplate = () => {
    api.get('/timesheets/template', { responseType: 'blob' }).then(res => {
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = 'timesheet_template.csv'
      a.click()
      window.URL.revokeObjectURL(url)
    })
  }

  const committedBatches = batches.filter(b => b.status === 'COMMITTED')

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Timesheets</h2>
        <button onClick={downloadTemplate} className="btn-secondary text-sm">Template</button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* Batch List */}
        <div className="lg:col-span-1">
          <div className="flex items-center justify-between mb-2">
            <h3 className="font-semibold text-xs uppercase tracking-wider text-gray-500">Batches</h3>
            <button onClick={() => setSelectedBatch(null)} className="text-xs text-primary-600 hover:text-primary-800 font-medium">+ New Upload</button>
          </div>
          <select
            value={clientFilter}
            onChange={(e) => { setClientFilter(e.target.value); setSelectedBatch(null) }}
            className="input w-full text-xs py-1.5 px-2 mb-2"
          >
            <option value="">All Clients</option>
            {clients.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <div className="max-h-[calc(100vh-290px)] overflow-y-auto">
          {isLoading ? (
            <div className="card p-8 text-center text-gray-400">Loading...</div>
          ) : (
            <div className="space-y-1">
              {batches.map(batch => (
                <div
                  key={batch.id}
                  onClick={() => loadBatchDetail(batch.id)}
                  className={`rounded border px-2.5 py-1.5 cursor-pointer transition-all hover:bg-gray-50 ${selectedBatch?.id === batch.id ? 'border-primary-500 bg-primary-50/30' : 'bg-white border-surface-100'}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-[11px] text-gray-900 truncate">{batch.filename}</span>
                    <span className={`text-[9px] px-1.5 py-0.5 rounded-full font-medium shrink-0 ${
                      batch.status === 'COMMITTED' ? 'bg-green-50 text-green-700' :
                      batch.status === 'VALIDATED' ? 'bg-blue-50 text-blue-700' :
                      batch.status === 'SUPERSEDED' ? 'bg-gray-100 text-gray-500' :
                      'bg-yellow-50 text-yellow-700'
                    }`}>{batch.status}</span>
                  </div>
                  <p className="text-[10px] text-gray-400">{new Date(batch.created_at).toLocaleDateString()}</p>
                </div>
              ))}
              {batches.length === 0 && (
                <div className="text-center py-8">
                  <p className="text-xs text-gray-400">No batches yet</p>
                </div>
              )}
            </div>
          )}
          </div>
        </div>

        {/* Batch Detail */}
        <div className="lg:col-span-3">
          {selectedBatch ? (
            <div className="card p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-lg font-bold text-gray-900">{selectedBatch.filename}</h3>
                  <div className="flex items-center gap-2 mt-1">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      selectedBatch.status === 'COMMITTED' ? 'bg-green-50 text-green-700 ring-1 ring-inset ring-green-600/10' :
                      selectedBatch.status === 'VALIDATED' ? 'bg-blue-50 text-blue-700 ring-1 ring-inset ring-blue-600/10' :
                      selectedBatch.status === 'PENDING_VALIDATION' ? 'bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-600/10' :
                      'bg-gray-50 text-gray-600 ring-1 ring-inset ring-gray-500/10'
                    }`}>
                      {selectedBatch.status === 'PENDING_VALIDATION' ? 'Pending' :
                       selectedBatch.status === 'VALIDATED' ? 'Validated' :
                       selectedBatch.status === 'COMMITTED' ? 'Committed' :
                       selectedBatch.status}
                    </span>
                    <span className="text-sm text-gray-500">{selectedBatch.total_rows} rows</span>
                  </div>
                </div>
                <div className="flex gap-2">
                  {selectedBatch.status === 'PENDING_VALIDATION' && (
                    <button
                      onClick={() => validateMutation.mutate(selectedBatch.id)}
                      disabled={validateMutation.isPending}
                      className="btn-secondary text-sm disabled:opacity-50"
                    >
                      {validateMutation.isPending ? 'Validating...' : 'Validate'}
                    </button>
                  )}
                  {selectedBatch.status === 'VALIDATED' && (
                    <button
                      onClick={() => validateMutation.mutate(selectedBatch.id)}
                      disabled={validateMutation.isPending}
                      className="btn-secondary text-sm disabled:opacity-50"
                    >
                      {validateMutation.isPending ? 'Revalidating...' : 'Revalidate'}
                    </button>
                  )}
                  {(selectedBatch.status === 'PENDING_VALIDATION' || selectedBatch.status === 'VALIDATED') && (
                    <button
                      onClick={() => { if (confirm('Delete this batch?')) deleteMutation.mutate(selectedBatch.id) }}
                      disabled={deleteMutation.isPending}
                      className="text-sm px-3 py-1.5 rounded-md border border-red-200 text-red-600 hover:bg-red-50 disabled:opacity-50"
                    >
                      {deleteMutation.isPending ? 'Deleting...' : 'Delete'}
                    </button>
                  )}
                  {selectedBatch.status === 'VALIDATED' && selectedBatch.valid_rows > 0 && selectedBatch.flagged_rows === 0 && (
                    <button
                      onClick={() => commitMutation.mutate(selectedBatch.id)}
                      disabled={commitMutation.isPending}
                      className="btn-primary text-sm disabled:opacity-50"
                    >
                      {commitMutation.isPending ? 'Committing...' : 'Commit'}
                    </button>
                  )}
                </div>
              </div>

              {validateMutation.isError && (
                <p className="text-red-600 text-sm mb-3">{(validateMutation.error as any)?.response?.data?.detail || 'Validation failed'}</p>
              )}
              {commitMutation.isError && (
                <p className="text-red-600 text-sm mb-3">{(commitMutation.error as any)?.response?.data?.detail || 'Commit failed'}</p>
              )}

              {selectedBatch.supersedes_batch_id && (
                <p className="text-sm text-gray-500 mb-4">Supersedes batch: <span className="font-mono text-xs">{selectedBatch.supersedes_batch_id}</span></p>
              )}

              {/* Tabs */}
              {user?.role === 'ADMIN' && (
                <div className="flex gap-1 mb-5 border-b border-surface-100">
                  <button
                    onClick={() => setBatchTab('rows')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${batchTab === 'rows' ? 'border-primary-500 text-primary-700' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
                  >
                    Rows
                  </button>
                  <button
                    onClick={() => setBatchTab('history')}
                    className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${batchTab === 'history' ? 'border-primary-500 text-primary-700' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
                  >
                    History
                  </button>
                </div>
              )}

              {batchTab === 'history' && user?.role === 'ADMIN' ? (
                <AuditHistory entityType="TimesheetBatch" entityId={selectedBatch.id} />
              ) : (
              <>
              {/* Valid Rows */}
              {selectedBatch.valid_row_list.length > 0 && (
                <div className="mb-6">
                  <h4 className="font-semibold text-green-700 text-sm mb-2">Valid Rows ({selectedBatch.valid_row_list.length})</h4>
                  <div className="overflow-x-auto border border-green-100 rounded-lg">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="bg-green-50">
                          <th className="text-left px-3 py-2 font-medium">#</th>
                          <th className="text-left px-3 py-2 font-medium">Employee</th>
                          <th className="text-left px-3 py-2 font-medium">Month Ending</th>
                          <th className="text-left px-3 py-2 font-medium">Project</th>
                          <th className="text-right px-3 py-2 font-medium">Hours</th>
                          <th className="text-left px-3 py-2 font-medium">Description</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-green-50">
                        {selectedBatch.valid_row_list.map(row => (
                          <tr key={row.id}>
                            <td className="px-3 py-2 text-gray-500">{row.row_number}</td>
                            <td className="px-3 py-2">{row.emp_name || <span className="font-mono text-gray-400">{row.emp_code}</span>}</td>
                            <td className="px-3 py-2">{row.week_ending}</td>
                            <td className="px-3 py-2">{row.project_code}</td>
                            <td className="px-3 py-2 text-right font-mono">{row.hours}</td>
                            <td className="px-3 py-2 text-gray-500 truncate max-w-[200px]">{row.task_description || '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Flagged Rows */}
              {selectedBatch.flagged_row_list.length > 0 && (
                <div>
                  <h4 className="font-semibold text-red-600 text-sm mb-2">Flagged Rows ({selectedBatch.flagged_row_list.length})</h4>
                  <div className="overflow-x-auto border border-red-100 rounded-lg">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="bg-red-50">
                          <th className="text-left px-3 py-2 font-medium">#</th>
                          <th className="text-left px-3 py-2 font-medium">Employee</th>
                          <th className="text-left px-3 py-2 font-medium">Month Ending</th>
                          <th className="text-left px-3 py-2 font-medium">Project</th>
                          <th className="text-right px-3 py-2 font-medium">Hours</th>
                          <th className="text-left px-3 py-2 font-medium">Reason</th>
                          <th className="text-left px-3 py-2 font-medium">AI Suggest</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-red-50">
                        {selectedBatch.flagged_row_list.map(row => (
                          <tr key={row.id}>
                            <td className="px-3 py-2 text-gray-500">{row.row_number}</td>
                            <td className="px-3 py-2">{row.emp_name || <span className="font-mono text-gray-400">{row.emp_code}</span>}</td>
                            <td className="px-3 py-2">{row.week_ending}</td>
                            <td className="px-3 py-2">{row.project_code}</td>
                            <td className="px-3 py-2 text-right font-mono">{row.hours}</td>
                            <td className="px-3 py-2 text-red-600 font-medium">{row.flag_reason}</td>
                            <td className="px-3 py-2">
                              {row.flag_reason?.includes('not found') ? (
                                suggestions[row.id] ? (
                                  <div className="space-y-0.5">
                                    {suggestions[row.id].length > 0 ? suggestions[row.id].map((s, i) => (
                                      <div key={i} className={`text-[10px] px-1.5 py-0.5 rounded ${
                                        s.confidence === 'high' ? 'bg-green-50 text-green-700' :
                                        s.confidence === 'medium' ? 'bg-blue-50 text-blue-700' :
                                        'bg-gray-50 text-gray-600'
                                      }`}>
                                        {s.type === 'employee' ? '👤' : '📁'} {s.name} <span className="opacity-60">({s.confidence})</span>
                                      </div>
                                    )) : (
                                      <span className="text-[10px] text-gray-400">No matches</span>
                                    )}
                                  </div>
                                ) : (
                                  <button
                                    onClick={() => fetchSuggestion(
                                      row.id,
                                      row.flag_reason?.includes('Employee') ? row.emp_code : '',
                                      row.flag_reason?.includes('Project') ? row.project_code : ''
                                    )}
                                    disabled={suggestingRow === row.id}
                                    className="text-[10px] text-primary-600 hover:text-primary-800 font-medium disabled:opacity-50"
                                  >
                                    {suggestingRow === row.id ? '...' : 'Suggest'}
                                  </button>
                                )
                              ) : (
                                <span className="text-[10px] text-gray-400">—</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {selectedBatch.valid_row_list.length === 0 && selectedBatch.flagged_row_list.length === 0 && (
                <p className="text-gray-400 text-center py-8">No row details available</p>
              )}
              </>
              )}
            </div>
          ) : (
            <div className="card p-6">
              <h3 className="text-sm font-semibold text-gray-900 mb-4">Upload Timesheet</h3>
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">File (CSV, Excel, or PDF)</label>
                  <input
                    type="file"
                    accept=".csv,.xls,.xlsx,.pdf"
                    onChange={e => setFile(e.target.files?.[0] || null)}
                    className="input text-sm file:mr-3 file:py-1 file:px-2 file:rounded-md file:border-0 file:text-xs file:font-medium file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-700 mb-1">Supersede (optional)</label>
                  <select value={supersedeBatchId} onChange={e => setSupersedeBatchId(e.target.value)} className="input text-sm">
                    <option value="">None (new batch)</option>
                    {committedBatches.map(b => (
                      <option key={b.id} value={b.id}>#{b.id.slice(0, 8)} — {b.filename}</option>
                    ))}
                  </select>
                </div>
                <button
                  onClick={() => uploadMutation.mutate()}
                  disabled={!file || uploadMutation.isPending}
                  className="btn-primary text-sm disabled:opacity-50"
                >
                  {uploadMutation.isPending ? 'Uploading...' : 'Upload'}
                </button>
                {uploadMutation.isError && (
                  <p className="text-red-600 text-sm">{(uploadMutation.error as any)?.response?.data?.detail || 'Upload failed'}</p>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
