import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../api/client'
import type { Assignment, SOW, SOWLine, Employee, Project } from '../../types'
import { useAuth } from '../../auth/AuthContext'
import AuditHistory from '../../components/AuditHistory'

interface AssignmentForm {
  employee_id: string
  sow_line_id: string
  valid_from: string
  valid_to: string
  allocation_pct: string
}

const emptyForm: AssignmentForm = {
  employee_id: '',
  sow_line_id: '',
  valid_from: '',
  valid_to: '',
  allocation_pct: '100',
}

export default function AssignmentsPage() {
  const [showModal, setShowModal] = useState(false)
  const [form, setForm] = useState<AssignmentForm>(emptyForm)
  const [projectFilter, setProjectFilter] = useState<string>('')
  const [selectedSOWId, setSelectedSOWId] = useState<string>('')
  const [historyId, setHistoryId] = useState<string | null>(null)
  const { user } = useAuth()
  const queryClient = useQueryClient()

  const { data: assignments = [], isLoading } = useQuery<Assignment[]>({
    queryKey: ['assignments', projectFilter],
    queryFn: () => api.get('/assignments', { params: { project_id: projectFilter || undefined } }).then(r => r.data),
  })

  const { data: projects = [] } = useQuery<Project[]>({
    queryKey: ['projects'],
    queryFn: () => api.get('/projects').then(r => r.data),
  })

  const { data: employees = [] } = useQuery<Employee[]>({
    queryKey: ['employees'],
    queryFn: () => api.get('/employees').then(r => r.data),
  })

  const { data: sows = [] } = useQuery<SOW[]>({
    queryKey: ['sows-active'],
    queryFn: () => api.get('/sows', { params: { status: 'ACTIVE' } }).then(r => r.data),
  })

  const { data: sowLines = [] } = useQuery<SOWLine[]>({
    queryKey: ['sow-lines', selectedSOWId],
    queryFn: () => selectedSOWId ? api.get(`/sows/${selectedSOWId}/lines`).then(r => r.data) : Promise.resolve([]),
    enabled: !!selectedSOWId,
  })

  const createMutation = useMutation({
    mutationFn: (data: AssignmentForm) => api.post('/assignments', {
      ...data,
      valid_to: data.valid_to || null,
      allocation_pct: data.allocation_pct,
    }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['assignments'] }); closeModal() },
  })

  const endMutation = useMutation({
    mutationFn: (id: string) => api.post(`/assignments/${id}/end`),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['assignments'] }) },
  })

  const closeModal = () => { setShowModal(false); setForm(emptyForm); setSelectedSOWId('') }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    createMutation.mutate(form)
  }

  const getProjectName = (projectId: string) => projects.find(p => p.id === projectId)?.name || '—'

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Employee Mappings</h2>
          <p className="text-sm text-gray-500 mt-1">Assign employees to SOW line items</p>
        </div>
        <button onClick={() => setShowModal(true)} className="btn-primary text-sm">+ New Mapping</button>
      </div>

      <div className="mb-6">
        <select
          value={projectFilter}
          onChange={(e) => setProjectFilter(e.target.value)}
          className="input max-w-sm"
        >
          <option value="">All Projects</option>
          {projects.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </div>

      {isLoading ? (
        <div className="card p-12 text-center text-gray-400">Loading...</div>
      ) : assignments.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <svg xmlns="http://www.w3.org/2000/svg" className="empty-state-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" /></svg>
            <p className="empty-state-title">No mappings found</p>
            <p className="empty-state-desc">Create a mapping to assign employees to SOW lines.</p>
            <button onClick={() => setShowModal(true)} className="btn-primary text-sm">+ New Mapping</button>
          </div>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-surface-200 bg-surface-50/80">
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Employee</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Code</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Role (SOW Line)</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Project</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Period</th>
                <th className="text-center px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Alloc %</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Status</th>
                <th className="text-right px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-100">
              {assignments.map(a => (
                <tr key={a.id} className="hover:bg-surface-50/70 transition-colors group">
                  <td className="px-5 py-4 font-medium text-gray-900">{a.employee_name || '—'}</td>
                  <td className="px-5 py-4 text-gray-600 font-mono text-xs">{a.employee_code || '—'}</td>
                  <td className="px-5 py-4 text-gray-600">{a.role_name || '—'}</td>
                  <td className="px-5 py-4 text-gray-600">{getProjectName(a.project_id)}</td>
                  <td className="px-5 py-4 text-gray-500 text-xs">{a.valid_from} — {a.valid_to || 'ongoing'}</td>
                  <td className="px-5 py-4 text-center font-mono">{a.allocation_pct}%</td>
                  <td className="px-5 py-4">
                    <span className={`status-dot ${a.status === 'ACTIVE' ? 'status-dot-green text-emerald-700' : 'status-dot-gray text-gray-500'}`}>{a.status}</span>
                  </td>
                  <td className="px-5 py-4 text-right">
                    <span className="inline-flex items-center gap-1">
                      {a.status === 'ACTIVE' && (
                        <div className="relative group/end">
                          <button
                            onClick={() => endMutation.mutate(a.id)}
                            className="p-1.5 rounded-md text-red-500 hover:text-red-700 hover:bg-red-50 transition-all"
                          >
                            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636" /></svg>
                          </button>
                          <span className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 px-2 py-1 text-[10px] font-medium text-white bg-gray-800 rounded whitespace-nowrap opacity-0 group-hover/end:opacity-100 pointer-events-none transition-opacity">End Mapping</span>
                        </div>
                      )}
                      {user?.role === 'ADMIN' && (
                        <div className="relative group/hist">
                          <button
                            onClick={() => setHistoryId(a.id)}
                            className="p-1.5 rounded-md text-primary-600 hover:text-primary-800 hover:bg-primary-50 transition-all"
                          >
                            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                          </button>
                          <span className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 px-2 py-1 text-[10px] font-medium text-white bg-gray-800 rounded whitespace-nowrap opacity-0 group-hover/hist:opacity-100 pointer-events-none transition-opacity">History</span>
                        </div>
                      )}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* History Modal */}
      {historyId && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-white rounded-card shadow-modal p-7 w-full max-w-lg animate-slide-up max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-5">
              <h3 className="text-lg font-bold text-gray-900">Mapping History</h3>
              <button onClick={() => setHistoryId(null)} className="text-gray-400 hover:text-gray-600">
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
              </button>
            </div>
            <AuditHistory entityType="EmployeeLineMapping" entityId={historyId} />
          </div>
        </div>
      )}

      {/* Create Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-white rounded-card shadow-modal p-7 w-full max-w-md animate-slide-up">
            <h3 className="text-lg font-bold text-gray-900 mb-5">New Employee Mapping</h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Employee</label>
                <select value={form.employee_id} onChange={e => setForm({ ...form, employee_id: e.target.value })} className="input" required>
                  <option value="">Select employee...</option>
                  {employees.filter(e => e.status === 'ACTIVE').map(e => (
                    <option key={e.id} value={e.id}>{e.name} ({e.emp_code})</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">SOW</label>
                <select value={selectedSOWId} onChange={e => { setSelectedSOWId(e.target.value); setForm({ ...form, sow_line_id: '' }) }} className="input" required>
                  <option value="">Select SOW...</option>
                  {sows.map(s => (
                    <option key={s.id} value={s.id}>{s.sow_number}</option>
                  ))}
                </select>
              </div>
              {selectedSOWId && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">SOW Line (Role)</label>
                  <select value={form.sow_line_id} onChange={e => {
                    const selectedLine = sowLines.find(l => l.id === e.target.value)
                    setForm({
                      ...form,
                      sow_line_id: e.target.value,
                      valid_from: selectedLine?.effective_from || '',
                      valid_to: selectedLine?.effective_to || '',
                    })
                  }} className="input" required>
                    <option value="">Select line...</option>
                    {sowLines.map(l => (
                      <option key={l.id} value={l.id}>
                        {l.role_name} {l.person_name ? `- ${l.person_name}` : `(${l.delivery_type}) — $${l.rate}/${l.rate_unit.toLowerCase()}`}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Start Date</label>
                  <input type="date" value={form.valid_from} onChange={e => setForm({ ...form, valid_from: e.target.value })} className="input" required />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">End Date</label>
                  <input type="date" value={form.valid_to} onChange={e => setForm({ ...form, valid_to: e.target.value })} className="input" placeholder="Optional" />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Allocation %</label>
                <input type="number" min="1" max="100" value={form.allocation_pct} onChange={e => setForm({ ...form, allocation_pct: e.target.value })} className="input" required />
              </div>
              {createMutation.isError && (
                <p className="text-red-600 text-sm">{(createMutation.error as any)?.response?.data?.detail || 'Save failed'}</p>
              )}
              <div className="flex justify-end gap-3 pt-3">
                <button type="button" onClick={closeModal} className="btn-secondary text-sm">Cancel</button>
                <button type="submit" disabled={createMutation.isPending} className="btn-primary text-sm disabled:opacity-50">
                  {createMutation.isPending ? 'Saving...' : 'Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
