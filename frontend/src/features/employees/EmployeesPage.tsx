import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../api/client'
import type { Employee } from '../../types'

interface EmployeeForm {
  name: string
  emp_code: string
  email: string
  location_country: string
  delivery_type: string
}

const emptyForm: EmployeeForm = { name: '', emp_code: '', email: '', location_country: '', delivery_type: 'OFFSHORE' }

export default function EmployeesPage() {
  const [search, setSearch] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [editingEmployee, setEditingEmployee] = useState<Employee | null>(null)
  const [form, setForm] = useState<EmployeeForm>(emptyForm)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const queryClient = useQueryClient()

  const { data: employees = [], isLoading } = useQuery<Employee[]>({
    queryKey: ['employees', search],
    queryFn: () => api.get('/employees', { params: { search: search || undefined } }).then((r) => r.data),
  })

  const saveMutation = useMutation({
    mutationFn: (data: EmployeeForm & { id?: string }) => {
      const payload = { ...data, email: data.email || null }
      if (data.id) return api.put(`/employees/${data.id}`, payload)
      return api.post('/employees', payload)
    },
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['employees'] }); closeModal() },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/employees/${id}`),
    onSuccess: () => { setDeleteError(null); queryClient.invalidateQueries({ queryKey: ['employees'] }) },
    onError: (err: any) => { setDeleteError(err.response?.data?.detail || 'Delete failed') },
  })

  const openCreate = () => { setEditingEmployee(null); setForm(emptyForm); setShowModal(true) }
  const openEdit = (emp: Employee) => {
    setEditingEmployee(emp)
    setForm({ name: emp.name, emp_code: emp.emp_code, email: emp.email || '', location_country: emp.location_country, delivery_type: emp.delivery_type })
    setShowModal(true)
  }
  const closeModal = () => { setShowModal(false); setEditingEmployee(null); setForm(emptyForm) }
  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); saveMutation.mutate({ ...form, id: editingEmployee?.id }) }

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Employees</h2>
          <p className="text-sm text-gray-500 mt-1">{employees.length} total employees</p>
        </div>
        <button onClick={openCreate} className="btn-primary text-sm">+ Add Employee</button>
      </div>

      <div className="mb-6">
        <input
          type="text"
          placeholder="Search by name or code..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="input max-w-sm"
        />
      </div>

      {deleteError && (
        <div className="mb-4 px-4 py-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700 flex items-center justify-between">
          <span>{deleteError}</span>
          <button onClick={() => setDeleteError(null)} className="text-red-500 hover:text-red-700 font-bold">×</button>
        </div>
      )}

      {isLoading ? (
        <div className="card p-12 text-center text-gray-400">Loading...</div>
      ) : employees.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <svg xmlns="http://www.w3.org/2000/svg" className="empty-state-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
            <p className="empty-state-title">No employees found</p>
            <p className="empty-state-desc">Add team members to start tracking assignments.</p>
            <button onClick={openCreate} className="btn-primary text-sm">+ Add Employee</button>
          </div>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-surface-200 bg-surface-50/80">
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Name</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Code</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Location</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Delivery</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Status</th>
                <th className="text-right px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-100">
              {employees.map((emp) => (
                <tr key={emp.id} className="hover:bg-surface-50/70 transition-colors group">
                  <td className="px-5 py-4 font-medium text-gray-900">{emp.name}</td>
                  <td className="px-5 py-4 font-mono text-xs text-gray-600">{emp.emp_code}</td>
                  <td className="px-5 py-4 text-gray-600">{emp.location_country}</td>
                  <td className="px-5 py-4">
                    <span className={
                      emp.delivery_type === 'ONSHORE' ? 'badge-blue' :
                      emp.delivery_type === 'OFFSHORE' ? 'badge-orange' : 'badge-teal'
                    }>
                      {emp.delivery_type}
                    </span>
                  </td>
                  <td className="px-5 py-4">
                    <span className={`status-dot ${emp.status === 'ACTIVE' ? 'status-dot-green text-emerald-700' : 'status-dot-gray text-gray-500'}`}>
                      {emp.status}
                    </span>
                  </td>
                  <td className="px-5 py-4 text-right">
                    <span className="inline-flex items-center gap-1">
                      <button onClick={() => openEdit(emp)} className="p-1.5 rounded-md text-primary-600 hover:text-primary-800 hover:bg-primary-50 transition-all" title="Edit">
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path d="M13.586 3.586a2 2 0 112.828 2.828l-.793.793-2.828-2.828.793-.793zM11.379 5.793L3 14.172V17h2.828l8.38-8.379-2.83-2.828z" /></svg>
                      </button>
                      <button
                        onClick={() => { if (confirm(`Delete "${emp.name}"?`)) deleteMutation.mutate(emp.id) }}
                        className="p-1.5 rounded-md text-red-500 hover:text-red-700 hover:bg-red-50 transition-all"
                        title="Delete"
                      >
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" /></svg>
                      </button>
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
            <h3 className="text-lg font-bold text-gray-900 mb-5">{editingEmployee ? 'Edit Employee' : 'New Employee'}</h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Name</label>
                <input type="text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="input" required />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Employee Code</label>
                  <input type="text" value={form.emp_code} onChange={(e) => setForm({ ...form, emp_code: e.target.value })} className="input" required disabled={!!editingEmployee} />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Email</label>
                  <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="input" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Country (2-letter)</label>
                  <input type="text" value={form.location_country} onChange={(e) => setForm({ ...form, location_country: e.target.value.toUpperCase().slice(0, 2) })} className="input" maxLength={2} required />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Delivery Type</label>
                  <select value={form.delivery_type} onChange={(e) => setForm({ ...form, delivery_type: e.target.value })} className="input">
                    <option value="ONSHORE">Onshore</option>
                    <option value="OFFSHORE">Offshore</option>
                    <option value="NEARSHORE">Nearshore</option>
                  </select>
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
