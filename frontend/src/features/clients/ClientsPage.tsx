import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../api/client'
import type { Client } from '../../types'

interface ClientForm {
  name: string
  billing_currency: string
  payment_terms_days: number
  primary_contact_name: string
  primary_contact_email: string
}

const emptyForm: ClientForm = {
  name: '',
  billing_currency: 'USD',
  payment_terms_days: 30,
  primary_contact_name: '',
  primary_contact_email: '',
}

const PAGE_SIZE = 50

export default function ClientsPage() {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)
  const [showModal, setShowModal] = useState(false)
  const [editingClient, setEditingClient] = useState<Client | null>(null)
  const [form, setForm] = useState<ClientForm>(emptyForm)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const queryClient = useQueryClient()

  const { data: clients = [], isLoading } = useQuery<Client[]>({
    queryKey: ['clients', search, page],
    queryFn: () => api.get('/clients', { params: { search: search || undefined, offset: page * PAGE_SIZE, limit: PAGE_SIZE } }).then((r) => r.data),
  })

  const saveMutation = useMutation({
    mutationFn: (data: ClientForm & { id?: string }) => {
      if (data.id) return api.put(`/clients/${data.id}`, data)
      return api.post('/clients', data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['clients'] })
      closeModal()
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/clients/${id}`),
    onSuccess: () => { setDeleteError(null); queryClient.invalidateQueries({ queryKey: ['clients'] }) },
    onError: (err: any) => { setDeleteError(err.response?.data?.detail || 'Delete failed') },
  })

  const openCreate = () => { setEditingClient(null); setForm(emptyForm); setShowModal(true) }
  const openEdit = (client: Client) => {
    setEditingClient(client)
    setForm({
      name: client.name,
      billing_currency: client.billing_currency,
      payment_terms_days: client.payment_terms_days,
      primary_contact_name: client.primary_contact_name || '',
      primary_contact_email: client.primary_contact_email || '',
    })
    setShowModal(true)
  }
  const closeModal = () => { setShowModal(false); setEditingClient(null); setForm(emptyForm) }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    saveMutation.mutate({ ...form, id: editingClient?.id })
  }

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Clients</h2>
          <p className="text-sm text-gray-500 mt-1">{clients.length} total clients</p>
        </div>
        <button onClick={openCreate} className="btn-primary text-sm">+ Add Client</button>
      </div>

      <div className="mb-6">
        <input
          type="text"
          placeholder="Search clients..."
          value={search}
          onChange={(e) => { setSearch(e.target.value); setPage(0) }}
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
      ) : clients.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <svg xmlns="http://www.w3.org/2000/svg" className="empty-state-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" /></svg>
            <p className="empty-state-title">No clients found</p>
            <p className="empty-state-desc">Get started by adding your first client.</p>
            <button onClick={openCreate} className="btn-primary text-sm">+ Add Client</button>
          </div>
        </div>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-surface-200 bg-surface-50/80">
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Name</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Currency</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Status</th>
                <th className="text-left px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Contact</th>
                <th className="text-right px-5 py-3.5 font-semibold text-gray-600 text-xs uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-100">
              {clients.map((client) => (
                <tr key={client.id} className="hover:bg-surface-50/70 transition-colors group">
                  <td className="px-5 py-4 font-medium text-gray-900">{client.name}</td>
                  <td className="px-5 py-4 text-gray-600 font-mono text-xs">{client.billing_currency}</td>
                  <td className="px-5 py-4">
                    <span className={`status-dot ${client.status === 'ACTIVE' ? 'status-dot-green text-emerald-700' : 'status-dot-gray text-gray-500'}`}>
                      {client.status}
                    </span>
                  </td>
                  <td className="px-5 py-4 text-gray-500">{client.primary_contact_name || '—'}</td>
                  <td className="px-5 py-4 text-right">
                    <span className="inline-flex items-center gap-1 opacity-70 group-hover:opacity-100 transition-opacity">
                      <button onClick={() => openEdit(client)} className="p-1.5 rounded-md text-primary-600 hover:text-primary-800 hover:bg-primary-50 transition-all" title="Edit">
                        <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path d="M13.586 3.586a2 2 0 112.828 2.828l-.793.793-2.828-2.828.793-.793zM11.379 5.793L3 14.172V17h2.828l8.38-8.379-2.83-2.828z" /></svg>
                      </button>
                      <button
                        onClick={() => { if (confirm(`Delete "${client.name}"?`)) deleteMutation.mutate(client.id) }}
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

      {/* Pagination */}
      {!isLoading && (clients.length === PAGE_SIZE || page > 0) && (
        <div className="flex items-center justify-between mt-4">
          <button
            onClick={() => setPage(p => Math.max(0, p - 1))}
            disabled={page === 0}
            className="text-sm px-3 py-1.5 rounded border border-surface-100 text-gray-600 hover:bg-surface-50 disabled:opacity-30 disabled:cursor-not-allowed"
          >
            Previous
          </button>
          <span className="text-xs text-gray-400">Page {page + 1}</span>
          <button
            onClick={() => setPage(p => p + 1)}
            disabled={clients.length < PAGE_SIZE}
            className="text-sm px-3 py-1.5 rounded border border-surface-100 text-gray-600 hover:bg-surface-50 disabled:opacity-30 disabled:cursor-not-allowed"
          >
            Next
          </button>
        </div>
      )}

      {showModal && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 animate-fade-in">
          <div className="bg-white rounded-card shadow-modal p-7 w-full max-w-md animate-slide-up">
            <h3 className="text-lg font-bold text-gray-900 mb-5">{editingClient ? 'Edit Client' : 'New Client'}</h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Name</label>
                <input type="text" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="input" required />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Currency</label>
                  <select value={form.billing_currency} onChange={(e) => setForm({ ...form, billing_currency: e.target.value })} className="input">
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                    <option value="INR">INR</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Payment Terms (days)</label>
                  <input type="number" value={form.payment_terms_days} onChange={(e) => setForm({ ...form, payment_terms_days: Number(e.target.value) })} className="input" />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Contact Name</label>
                <input type="text" value={form.primary_contact_name} onChange={(e) => setForm({ ...form, primary_contact_name: e.target.value })} className="input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Contact Email</label>
                <input type="email" value={form.primary_contact_email} onChange={(e) => setForm({ ...form, primary_contact_email: e.target.value })} className="input" />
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
