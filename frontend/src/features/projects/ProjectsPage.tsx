import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../api/client'
import type { Project, Client } from '../../types'

interface ProjectForm {
  client_id: string
  name: string
  type: string
  start_date: string
  end_date: string
  delivery_manager: string
}

const emptyForm: ProjectForm = { client_id: '', name: '', type: 'TM', start_date: '', end_date: '', delivery_manager: '' }

export default function ProjectsPage() {
  const [clientFilter, setClientFilter] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [editingProject, setEditingProject] = useState<Project | null>(null)
  const [form, setForm] = useState<ProjectForm>(emptyForm)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const queryClient = useQueryClient()

  const { data: clients = [] } = useQuery<Client[]>({
    queryKey: ['clients'],
    queryFn: () => api.get('/clients').then((r) => r.data),
  })

  const { data: projects = [], isLoading } = useQuery<Project[]>({
    queryKey: ['projects', clientFilter],
    queryFn: () => api.get('/projects', { params: { client_id: clientFilter || undefined } }).then((r) => r.data),
  })

  const saveMutation = useMutation({
    mutationFn: (data: ProjectForm & { id?: string }) => {
      const payload = { ...data, end_date: data.end_date || null, delivery_manager: data.delivery_manager || null }
      if (data.id) return api.put(`/projects/${data.id}`, payload)
      return api.post('/projects', payload)
    },
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['projects'] }); closeModal() },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/projects/${id}`),
    onSuccess: () => { setDeleteError(null); queryClient.invalidateQueries({ queryKey: ['projects'] }) },
    onError: (err: any) => { setDeleteError(err.response?.data?.detail || 'Delete failed') },
  })

  const openCreate = () => { setEditingProject(null); setForm({ ...emptyForm, client_id: clientFilter || '' }); setShowModal(true) }
  const openEdit = (p: Project) => {
    setEditingProject(p)
    setForm({ client_id: p.client_id, name: p.name, type: p.type, start_date: p.start_date, end_date: p.end_date || '', delivery_manager: p.delivery_manager || '' })
    setShowModal(true)
  }
  const closeModal = () => { setShowModal(false); setEditingProject(null); setForm(emptyForm) }
  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); saveMutation.mutate({ ...form, id: editingProject?.id }) }
  const clientName = (id: string) => clients.find((c) => c.id === id)?.name || '—'

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Projects</h2>
          <p className="text-sm text-gray-500 mt-1">{projects.length} total projects</p>
        </div>
        <button onClick={openCreate} className="btn-primary text-sm">+ Add Project</button>
      </div>

      <div className="mb-6">
        <select value={clientFilter} onChange={(e) => setClientFilter(e.target.value)} className="input max-w-xs">
          <option value="">All Clients</option>
          {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>

      {deleteError && (
        <div className="mb-4 px-4 py-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700 flex items-center justify-between">
          <span>{deleteError}</span>
          <button onClick={() => setDeleteError(null)} className="text-red-500 hover:text-red-700 font-bold">×</button>
        </div>
      )}

      {isLoading ? (
        <div className="card p-12 text-center text-gray-400">Loading...</div>
      ) : projects.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <svg xmlns="http://www.w3.org/2000/svg" className="empty-state-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" /></svg>
            <p className="empty-state-title">No projects found</p>
            <p className="empty-state-desc">Create a project to start tracking work.</p>
            <button onClick={openCreate} className="btn-primary text-sm">+ Add Project</button>
          </div>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-surface-200 bg-surface-50/80">
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Name</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Client</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Type</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Status</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Start</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">End</th>
                <th className="text-right px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-100">
              {projects.map((project) => (
                <tr key={project.id} className="hover:bg-surface-50/70 transition-colors group">
                  <td className="px-5 py-4 font-medium text-gray-900">{project.name}</td>
                  <td className="px-5 py-4 text-gray-600">{clientName(project.client_id)}</td>
                  <td className="px-5 py-4">
                    <span className={project.type === 'TM' ? 'badge-blue' : 'badge-purple'}>
                      {project.type === 'TM' ? 'T&M' : 'Fixed'}
                    </span>
                  </td>
                  <td className="px-5 py-4">
                    <span className={`status-dot ${
                      project.status === 'ACTIVE' ? 'status-dot-green text-emerald-700' :
                      project.status === 'DRAFT' ? 'status-dot-yellow text-amber-700' : 'status-dot-gray text-gray-500'
                    }`}>
                      {project.status}
                    </span>
                  </td>
                  <td className="px-5 py-4 text-gray-600 font-mono text-xs">{project.start_date}</td>
                  <td className="px-5 py-4 text-gray-600 font-mono text-xs">{project.end_date || '—'}</td>
                  <td className="px-5 py-4 text-right">
                    <span className="inline-flex items-center gap-1 opacity-70 group-hover:opacity-100 transition-opacity">
                      <button onClick={() => openEdit(project)} className="p-1.5 rounded-md text-primary-600 hover:text-primary-800 hover:bg-primary-50 transition-all" title="Edit">
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path d="M13.586 3.586a2 2 0 112.828 2.828l-.793.793-2.828-2.828.793-.793zM11.379 5.793L3 14.172V17h2.828l8.38-8.379-2.83-2.828z" /></svg>
                      </button>
                      {project.status === 'DRAFT' && (
                        <button
                          onClick={() => { if (confirm(`Delete "${project.name}"?`)) deleteMutation.mutate(project.id) }}
                          className="p-1.5 rounded-md text-red-500 hover:text-red-700 hover:bg-red-50 transition-all"
                          title="Delete"
                        >
                          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" /></svg>
                        </button>
                      )}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showModal && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-white rounded-card shadow-modal p-7 w-full max-w-md animate-slide-up">
            <h3 className="text-lg font-bold text-gray-900 mb-5">{editingProject ? 'Edit Project' : 'New Project'}</h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Client</label>
                <select value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className="input" required disabled={!!editingProject}>
                  <option value="">Select client...</option>
                  {clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Name</label>
                <input type="text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="input" required disabled={editingProject?.status === 'ACTIVE'} />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Type</label>
                  <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })} className="input" disabled={editingProject?.status !== 'DRAFT' && !!editingProject}>
                    <option value="TM">T&M</option>
                    <option value="PERIOD">Fixed</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Delivery Manager</label>
                  <input type="text" value={form.delivery_manager} onChange={(e) => setForm({ ...form, delivery_manager: e.target.value })} className="input" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Start Date</label>
                  <input type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} className="input" required />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">End Date</label>
                  <input type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} className="input" />
                </div>
              </div>
              {saveMutation.isError && (
                <p className="text-red-600 text-sm font-medium">{(saveMutation.error as any)?.response?.data?.detail || 'Save failed'}</p>
              )}
              <div className="flex justify-end gap-3 pt-3">
                <button type="button" onClick={closeModal} className="btn-secondary text-sm">Cancel</button>
                <button type="submit" disabled={saveMutation.isPending} className="btn-primary text-sm disabled:opacity-50">
                  {saveMutation.isPending ? 'Saving...' : 'Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
