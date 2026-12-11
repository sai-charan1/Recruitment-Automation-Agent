// Same-origin by default (the Vite dev server proxies /api; the backend serves the built UI).
// Set VITE_API_URL only when the API lives on another origin.
export const API_BASE = import.meta.env.VITE_API_URL ?? ''

const KEY = 'recruiter_token'
export const getToken = () => { try { return sessionStorage.getItem(KEY) || '' } catch { return '' } }
export const setToken = (t) => { try { t ? sessionStorage.setItem(KEY, t) : sessionStorage.removeItem(KEY) } catch { /* private mode */ } }

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status }
}

export async function api(path, { method = 'GET', json, form, auth = true } = {}) {
  const headers = {}
  const t = getToken()
  if (auth && t) headers.Authorization = `Bearer ${t}`
  let body
  if (json !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(json) }
  if (form) body = form
  const res = await fetch(`${API_BASE}${path}`, { method, headers, body })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const j = await res.json()
      detail = typeof j.detail === 'string' ? j.detail : 'Check the values and try again.'
    } catch { /* not JSON */ }
    throw new ApiError(res.status, detail)
  }
  return res.json()
}

// Media links open in a new tab and cannot send headers, so they carry the token in the URL.
export const mediaUrl = (path) => `${API_BASE}${path}${getToken() ? `?access_token=${encodeURIComponent(getToken())}` : ''}`
