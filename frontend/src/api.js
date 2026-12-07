const API_BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`)
  }
  return data
}

export const api = {
  getOverview: () => request('/overview'),
  createBooking: (payload) =>
    request('/bookings', { method: 'POST', body: JSON.stringify(payload) }),
  createDisruption: (payload) =>
    request('/disruptions', { method: 'POST', body: JSON.stringify(payload) }),
  getDisruptionOffers: (id) => request(`/disruptions/${id}/offers`),
  resolveDisruption: (id) =>
    request(`/disruptions/${id}/resolve`, { method: 'POST' }),
  approveOffer: (id) =>
    request(`/offers/${id}/approve`, { method: 'POST' }),
  respondOffer: (id, decision) =>
    request(`/offers/${id}/respond`, {
      method: 'POST',
      body: JSON.stringify({ decision }),
    }),
  expireOffer: (id) =>
    request(`/offers/${id}/expire`, { method: 'POST' }),
  resetDemo: () => request('/reset-demo', { method: 'POST' }),
}

export function formatSlotTime(isoString) {
  if (!isoString) return '—'
  const date = new Date(isoString)
  return date.toLocaleString('en-LK', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

export function formatTimeOnly(isoString) {
  if (!isoString) return '—'
  const date = new Date(isoString)
  return date.toLocaleTimeString('en-LK', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
}

export function formatLKR(amount) {
  return `LKR ${Number(amount || 0).toLocaleString('en-LK')}`
}
