import { useState, useEffect } from 'react'
import api from '../../api/client'
import { useAuth } from '../../auth/AuthContext'

interface CurrencySettings {
  base_currency: string
  exchange_rates: Record<string, number>
}

export default function SettingsPage() {
  const { user } = useAuth()
  const [settings, setSettings] = useState<CurrencySettings | null>(null)
  const [baseCurrency, setBaseCurrency] = useState('')
  const [rates, setRates] = useState<{ currency: string; rate: string }[]>([])
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)
  const [newCurrency, setNewCurrency] = useState('')

  useEffect(() => {
    api.get<CurrencySettings>('/settings/currency').then(res => {
      setSettings(res.data)
      setBaseCurrency(res.data.base_currency)
      setRates(
        Object.entries(res.data.exchange_rates).map(([currency, rate]) => ({
          currency,
          rate: String(rate),
        }))
      )
    })
  }, [])

  const handleSave = async () => {
    setSaving(true)
    setMessage(null)
    try {
      const exchange_rates: Record<string, number> = {}
      rates.forEach(r => {
        if (r.currency.trim()) exchange_rates[r.currency.trim().toUpperCase()] = parseFloat(r.rate) || 0
      })
      const res = await api.put<CurrencySettings>('/settings/currency', {
        base_currency: baseCurrency,
        exchange_rates,
      })
      setSettings(res.data)
      setMessage({ type: 'success', text: 'Currency settings saved' })
    } catch (err: any) {
      setMessage({ type: 'error', text: err?.response?.data?.detail || 'Failed to save' })
    } finally {
      setSaving(false)
    }
  }

  const addCurrency = () => {
    if (newCurrency.trim() && !rates.find(r => r.currency.toUpperCase() === newCurrency.trim().toUpperCase())) {
      setRates([...rates, { currency: newCurrency.trim().toUpperCase(), rate: '1' }])
      setNewCurrency('')
    }
  }

  const removeCurrency = (idx: number) => {
    setRates(rates.filter((_, i) => i !== idx))
  }

  if (!settings) {
    return <div className="animate-pulse h-40 bg-surface-100 rounded-xl"></div>
  }

  return (
    <div className="animate-fade-in max-w-2xl">
      <h2 className="text-2xl font-bold text-gray-900 mb-6">Settings</h2>

      <div className="card p-6">
        <h3 className="text-sm font-semibold text-gray-900 mb-4">Currency Configuration</h3>
        <p className="text-xs text-gray-500 mb-4">
          Set the base currency and exchange rates (rate = value of 1 unit in USD equivalent). Used for the dashboard donut chart to normalize cross-currency values.
        </p>

        <div className="mb-4">
          <label className="block text-xs font-medium text-gray-700 mb-1">Base Currency</label>
          <select
            value={baseCurrency}
            onChange={e => setBaseCurrency(e.target.value)}
            className="input text-sm w-40"
          >
            {rates.map(r => (
              <option key={r.currency} value={r.currency}>{r.currency}</option>
            ))}
          </select>
        </div>

        <div className="mb-4">
          <label className="block text-xs font-medium text-gray-700 mb-2">Exchange Rates</label>
          <div className="space-y-2">
            {rates.map((r, i) => (
              <div key={i} className="flex items-center gap-2">
                <input
                  value={r.currency}
                  onChange={e => {
                    const updated = [...rates]
                    updated[i] = { ...r, currency: e.target.value.toUpperCase() }
                    setRates(updated)
                  }}
                  className="input text-sm w-20 font-mono"
                  maxLength={4}
                />
                <span className="text-xs text-gray-400">=</span>
                <input
                  type="number"
                  step="0.0001"
                  value={r.rate}
                  onChange={e => {
                    const updated = [...rates]
                    updated[i] = { ...r, rate: e.target.value }
                    setRates(updated)
                  }}
                  className="input text-sm w-32 font-mono"
                />
                <span className="text-xs text-gray-400">USD</span>
                <button
                  onClick={() => removeCurrency(i)}
                  className="text-red-400 hover:text-red-600 text-sm px-1"
                >
                  x
                </button>
              </div>
            ))}
          </div>
          <div className="flex items-center gap-2 mt-2">
            <input
              value={newCurrency}
              onChange={e => setNewCurrency(e.target.value.toUpperCase())}
              placeholder="e.g. AUD"
              className="input text-sm w-20 font-mono"
              maxLength={4}
              onKeyDown={e => e.key === 'Enter' && addCurrency()}
            />
            <button onClick={addCurrency} className="text-xs text-primary-600 hover:text-primary-800 font-medium">
              + Add
            </button>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleSave}
            disabled={saving}
            className="btn-primary text-sm disabled:opacity-50"
          >
            {saving ? 'Saving...' : 'Save Settings'}
          </button>
          {message && (
            <span className={`text-sm ${message.type === 'success' ? 'text-green-600' : 'text-red-600'}`}>
              {message.text}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}
