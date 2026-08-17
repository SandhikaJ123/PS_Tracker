import { useState, useEffect, useCallback } from 'react'
import api from '../../api/client'

interface User { id: string; name: string; email: string; role: string; status: string }
interface Client { id: string; name: string; status: string }
interface AccessMapping { id: string; user_id: string; client_id: string; user_name?: string; client_name?: string }

interface Toast {
  message: string
  type: 'success' | 'error'
}

export default function AccessMappingsPage() {
  const [users, setUsers] = useState<User[]>([])
  const [clients, setClients] = useState<Client[]>([])
  const [selectedUserId, setSelectedUserId] = useState<string>('')
  const [mappings, setMappings] = useState<AccessMapping[]>([])
  const [loading, setLoading] = useState(false)
  const [loadingUsers, setLoadingUsers] = useState(true)
  const [loadingClients, setLoadingClients] = useState(true)
  const [togglingClients, setTogglingClients] = useState<Set<string>>(new Set())
  const [toast, setToast] = useState<Toast | null>(null)
  const [showCopyModal, setShowCopyModal] = useState(false)
  const [showOffboardConfirm, setShowOffboardConfirm] = useState(false)
  const [offboarding, setOffboarding] = useState(false)
  const [copying, setCopying] = useState(false)

  const showToast = useCallback((message: string, type: 'success' | 'error') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }, [])

  // Load users and clients on mount
  useEffect(() => {
    async function loadUsers() {
      try {
        const res = await api.get('/users')
        setUsers(res.data)
      } catch {
        showToast('Failed to load users', 'error')
      } finally {
        setLoadingUsers(false)
      }
    }

    async function loadClients() {
      try {
        const res = await api.get('/clients')
        setClients(res.data)
      } catch {
        showToast('Failed to load clients', 'error')
      } finally {
        setLoadingClients(false)
      }
    }

    loadUsers()
    loadClients()
  }, [showToast])

  // Load mappings when user is selected
  useEffect(() => {
    if (!selectedUserId) {
      setMappings([])
      return
    }

    async function loadMappings() {
      setLoading(true)
      try {
        const res = await api.get(`/access-mappings/by-user/${selectedUserId}`)
        setMappings(res.data.clients || [])
      } catch {
        showToast('Failed to load access mappings', 'error')
        setMappings([])
      } finally {
        setLoading(false)
      }
    }

    loadMappings()
  }, [selectedUserId, showToast])

  const accessibleClientIds = new Set(mappings.map((m) => m.client_id))

  async function handleToggleClient(clientId: string) {
    if (!selectedUserId) return

    setTogglingClients((prev) => new Set(prev).add(clientId))

    try {
      if (accessibleClientIds.has(clientId)) {
        // Revoke access - find the mapping and delete it
        const mapping = mappings.find((m) => m.client_id === clientId)
        if (mapping) {
          await api.delete(`/access-mappings/${mapping.id}`)
          setMappings((prev) => prev.filter((m) => m.id !== mapping.id))
          showToast('Access revoked', 'success')
        }
      } else {
        // Grant access
        const res = await api.post('/access-mappings', {
          user_id: selectedUserId,
          client_id: clientId,
        })
        setMappings((prev) => [...prev, res.data])
        showToast('Access granted', 'success')
      }
    } catch {
      showToast('Failed to update access', 'error')
    } finally {
      setTogglingClients((prev) => {
        const next = new Set(prev)
        next.delete(clientId)
        return next
      })
    }
  }

  async function handleCopyAccess(sourceUserId: string) {
    if (!selectedUserId || !sourceUserId) return

    setCopying(true)
    try {
      await api.post(`/access-mappings/users/${selectedUserId}/copy-access-from`, {
        source_user_id: sourceUserId,
      })
      // Reload mappings
      const res = await api.get(`/access-mappings/by-user/${selectedUserId}`)
      setMappings(res.data.clients || [])
      showToast('Access copied successfully', 'success')
      setShowCopyModal(false)
    } catch {
      showToast('Failed to copy access', 'error')
    } finally {
      setCopying(false)
    }
  }

  async function handleOffboard() {
    if (!selectedUserId) return

    setOffboarding(true)
    try {
      await api.post(`/access-mappings/users/${selectedUserId}/offboard`)
      setMappings([])
      setSelectedUserId('')
      showToast('User offboarded successfully', 'success')
      setShowOffboardConfirm(false)
      // Reload users to reflect status change
      const res = await api.get('/users')
      setUsers(res.data)
    } catch {
      showToast('Failed to offboard user', 'error')
    } finally {
      setOffboarding(false)
    }
  }

  const selectedUser = users.find((u) => u.id === selectedUserId)

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      {/* Toast */}
      {toast && (
        <div
          className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg text-sm font-medium transition-all ${
            toast.type === 'success'
              ? 'bg-green-50 text-green-800 border border-green-200'
              : 'bg-red-50 text-red-800 border border-red-200'
          }`}
        >
          {toast.message}
        </div>
      )}

      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Access Mappings</h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage which users have access to which clients.
        </p>
      </div>

      {/* User Selector */}
      <div className="bg-white rounded-xl border border-surface-100 shadow-sm p-6 mb-6">
        <label htmlFor="user-select" className="block text-sm font-medium text-gray-700 mb-2">
          Select User
        </label>
        {loadingUsers ? (
          <div className="text-sm text-gray-500">Loading users...</div>
        ) : (
          <select
            id="user-select"
            value={selectedUserId}
            onChange={(e) => setSelectedUserId(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          >
            <option value="">-- Choose a user --</option>
            {users.map((user) => (
              <option key={user.id} value={user.id}>
                {user.name} ({user.email}) - {user.role}
                {user.status !== 'ACTIVE' ? ` [${user.status}]` : ''}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Access Management */}
      {selectedUserId && (
        <div className="bg-white rounded-xl border border-surface-100 shadow-sm p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">
              Client Access for {selectedUser?.name ?? 'User'}
            </h2>
            <div className="flex gap-2">
              <button
                onClick={() => setShowCopyModal(true)}
                className="bg-primary-600 hover:bg-primary-700 text-white rounded-btn px-4 py-2 text-sm font-medium"
              >
                Copy Access From...
              </button>
              <button
                onClick={() => setShowOffboardConfirm(true)}
                className="bg-red-600 hover:bg-red-700 text-white rounded-btn px-4 py-2 text-sm font-medium"
              >
                Offboard User
              </button>
            </div>
          </div>

          {loading || loadingClients ? (
            <div className="py-8 text-center text-sm text-gray-500">Loading...</div>
          ) : clients.length === 0 ? (
            <div className="py-8 text-center text-sm text-gray-500">No clients found.</div>
          ) : (
            <div className="divide-y divide-gray-100">
              {clients.map((client) => {
                const hasAccess = accessibleClientIds.has(client.id)
                const isToggling = togglingClients.has(client.id)

                return (
                  <label
                    key={client.id}
                    className="flex items-center gap-3 py-3 px-2 hover:bg-gray-50 rounded-lg cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={hasAccess}
                      disabled={isToggling}
                      onChange={() => handleToggleClient(client.id)}
                      className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    <div className="flex-1 min-w-0">
                      <span className="text-sm font-medium text-gray-900">{client.name}</span>
                      {client.status !== 'ACTIVE' && (
                        <span className="ml-2 text-xs text-gray-400">({client.status})</span>
                      )}
                    </div>
                    {isToggling && (
                      <span className="text-xs text-gray-400">Saving...</span>
                    )}
                  </label>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* Copy Access Modal */}
      {showCopyModal && (
        <div className="fixed inset-0 z-40 flex items-center justify-center">
          <div
            className="fixed inset-0 bg-black/40"
            onClick={() => !copying && setShowCopyModal(false)}
          />
          <div className="relative bg-white rounded-xl border border-surface-100 shadow-lg p-6 w-full max-w-md mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Copy Access From Another User</h3>
            <p className="text-sm text-gray-500 mb-4">
              Select a user whose client access will be copied to{' '}
              <strong>{selectedUser?.name}</strong>.
            </p>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {users
                .filter((u) => u.id !== selectedUserId && u.status === 'ACTIVE')
                .map((user) => (
                  <button
                    key={user.id}
                    disabled={copying}
                    onClick={() => handleCopyAccess(user.id)}
                    className="w-full text-left px-3 py-2 rounded-lg hover:bg-gray-50 border border-gray-200 text-sm disabled:opacity-50"
                  >
                    <span className="font-medium text-gray-900">{user.name}</span>
                    <span className="ml-2 text-gray-500">{user.email}</span>
                  </button>
                ))}
            </div>
            {copying && (
              <div className="mt-3 text-sm text-gray-500">Copying access...</div>
            )}
            <div className="mt-4 flex justify-end">
              <button
                onClick={() => setShowCopyModal(false)}
                disabled={copying}
                className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-gray-900 disabled:opacity-50"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Offboard Confirmation Modal */}
      {showOffboardConfirm && (
        <div className="fixed inset-0 z-40 flex items-center justify-center">
          <div
            className="fixed inset-0 bg-black/40"
            onClick={() => !offboarding && setShowOffboardConfirm(false)}
          />
          <div className="relative bg-white rounded-xl border border-surface-100 shadow-lg p-6 w-full max-w-md mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Offboard User</h3>
            <p className="text-sm text-gray-600 mb-4">
              Are you sure you want to offboard <strong>{selectedUser?.name}</strong>? This will
              deactivate their account and revoke all client access. This action cannot be easily
              undone.
            </p>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setShowOffboardConfirm(false)}
                disabled={offboarding}
                className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-gray-900 disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                onClick={handleOffboard}
                disabled={offboarding}
                className="bg-red-600 hover:bg-red-700 text-white rounded-btn px-4 py-2 text-sm font-medium disabled:opacity-50"
              >
                {offboarding ? 'Offboarding...' : 'Confirm Offboard'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
