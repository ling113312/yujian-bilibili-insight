const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')

async function request(path, options = {}) {
  const response = await fetch(API_BASE + path, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  const text = await response.text()
  let data = {}
  try {
    data = text ? JSON.parse(text) : {}
  } catch {
    data = { error: text }
  }
  if (!response.ok) {
    throw new Error(data.error || data.message || `请求失败（${response.status}）`)
  }
  return data
}

export const api = {
  state: () => request('/api/state'),
  hotWords: () => request('/api/hot/words'),
  analyze: (payload) =>
    request('/api/analyze', { method: 'POST', body: JSON.stringify(payload) }),
  hotspot: (payload) =>
    request('/api/hotspot', { method: 'POST', body: JSON.stringify(payload) }),
  randomHot: () => request('/api/hotspot/random', { method: 'POST', body: '{}' }),
  chat: (q) => request('/api/chat', { method: 'POST', body: JSON.stringify({ q }) }),
  config: (payload) =>
    request('/api/config', { method: 'POST', body: JSON.stringify(payload) }),
}

export const exportUrl = (path) => API_BASE + path
