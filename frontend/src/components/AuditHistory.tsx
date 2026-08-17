import { useEffect, useState } from 'react'
import api from '../api/client'

interface AuditEntry {
  id: string
  entity_type: string
  entity_id: string
  action: string
  field_name: string | null
  old_value: string | null
  new_value: string | null
  changed_by: string
  changed_by_name: string | null
  changed_at: string
}

interface AuditHistoryProps {
  entityType: string
  entityId: string
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function getActionBadge(action: string) {
  const map: Record<string, { bg: string; text: string }> = {
    Create: { bg: 'bg-green-100', text: 'text-green-700' },
    Update: { bg: 'bg-blue-100', text: 'text-blue-700' },
    Deactivate: { bg: 'bg-red-100', text: 'text-red-700' },
    Activate: { bg: 'bg-emerald-100', text: 'text-emerald-700' },
    Supersede: { bg: 'bg-purple-100', text: 'text-purple-700' },
    Grant: { bg: 'bg-green-100', text: 'text-green-700' },
    Revoke: { bg: 'bg-red-100', text: 'text-red-700' },
    Offboard: { bg: 'bg-red-100', text: 'text-red-700' },
  }
  const style = map[action] || { bg: 'bg-gray-100', text: 'text-gray-700' }
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${style.bg} ${style.text}`}>
      {action}
    </span>
  )
}

export default function AuditHistory({ entityType, entityId }: AuditHistoryProps) {
  const [entries, setEntries] = useState<AuditEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [offset, setOffset] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const pageSize = 50

  useEffect(() => {
    fetchHistory(0)
  }, [entityType, entityId])

  async function fetchHistory(newOffset: number) {
    try {
      setLoading(true)
      setError(null)
      const res = await api.get<AuditEntry[]>('/audit-log', {
        params: {
          entity_type: entityType,
          entity_id: entityId,
          offset: newOffset,
          limit: pageSize,
        },
      })
      setEntries(res.data)
      setOffset(newOffset)
      setHasMore(res.data.length === pageSize)
    } catch {
      setError('Failed to load history')
    } finally {
      setLoading(false)
    }
  }

  if (loading && entries.length === 0) {
    return (
      <div className="py-6 text-center text-gray-400 text-sm">Loading history...</div>
    )
  }

  if (error) {
    return (
      <div className="py-6 text-center text-red-500 text-sm">{error}</div>
    )
  }

  if (entries.length === 0) {
    return (
      <div className="py-6 text-center text-gray-400 text-sm">No history records found.</div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="divide-y divide-surface-100 border border-surface-100 rounded-lg overflow-hidden">
        {entries.map((entry) => (
          <div key={entry.id} className="px-4 py-3 bg-white hover:bg-surface-50 transition-colors">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 min-w-0">
                {getActionBadge(entry.action)}
                {entry.field_name && (
                  <span className="text-sm text-gray-600 font-mono truncate">
                    {entry.field_name}
                  </span>
                )}
              </div>
              <div className="text-xs text-gray-400 whitespace-nowrap">
                {formatDate(entry.changed_at)}
              </div>
            </div>
            {entry.field_name && (entry.old_value || entry.new_value) && (
              <div className="mt-1.5 flex items-center gap-2 text-xs">
                {entry.old_value && (
                  <span className="bg-red-50 text-red-600 rounded px-1.5 py-0.5 font-mono truncate max-w-[200px]">
                    {entry.old_value}
                  </span>
                )}
                {entry.old_value && entry.new_value && (
                  <span className="text-gray-300">&rarr;</span>
                )}
                {entry.new_value && (
                  <span className="bg-green-50 text-green-600 rounded px-1.5 py-0.5 font-mono truncate max-w-[200px]">
                    {entry.new_value}
                  </span>
                )}
              </div>
            )}
            <div className="mt-1 text-xs text-gray-400">
              by {entry.changed_by_name || entry.changed_by.slice(0, 8)}
            </div>
          </div>
        ))}
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => fetchHistory(Math.max(0, offset - pageSize))}
          disabled={offset === 0}
          className="text-xs px-3 py-1.5 rounded border border-surface-100 text-gray-600 hover:bg-surface-50 disabled:opacity-30 disabled:cursor-not-allowed"
        >
          Previous
        </button>
        <span className="text-xs text-gray-400">
          Showing {offset + 1}&ndash;{offset + entries.length}
        </span>
        <button
          onClick={() => fetchHistory(offset + pageSize)}
          disabled={!hasMore}
          className="text-xs px-3 py-1.5 rounded border border-surface-100 text-gray-600 hover:bg-surface-50 disabled:opacity-30 disabled:cursor-not-allowed"
        >
          Next
        </button>
      </div>
    </div>
  )
}
