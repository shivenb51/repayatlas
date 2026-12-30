// All network calls go through here, so sign-in and error handling live in one place.
import { useCallback, useEffect, useState } from 'react'

const KEY = 'repayatlas-session'
export const session = {
  get: () => JSON.parse(localStorage.getItem(KEY) || 'null'),
  set: (value) => localStorage.setItem(KEY, JSON.stringify(value)),
  clear: () => localStorage.removeItem(KEY),
}

/** Turns {a: 1, b: ''} into "a=1", skipping empty filters. */
export const query = (params) =>
  new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString()

async function request(path, options = {}) {
  const token = session.get()?.token
  let response
  try {
    response = await fetch(`/api${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(token && { Authorization: `Bearer ${token}` }) },
    })
  } catch {
    throw new Error('Cannot reach the RepayAtlas API. Check that the backend is running on port 8000.')
  }
  if (response.status === 401 && token) {
    session.clear()
    window.location.assign('/login')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || 'Cannot reach the RepayAtlas API. Check that the backend is running on port 8000.')
  }
  return response
}

export const api = {
  get: (path) => request(path).then((r) => r.json()),
  post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) }).then((r) => r.json()),
  async download(path) {
    const response = await request(path)
    const name = response.headers.get('Content-Disposition')?.match(/filename="(.+)"/)?.[1] ?? 'report.csv'
    const url = URL.createObjectURL(await response.blob())
    Object.assign(document.createElement('a'), { href: url, download: name }).click()
    URL.revokeObjectURL(url)
    return name
  },
}

/** Loads a path and reloads when it changes. Old data stays on screen while new data loads. */
export function useApi(path) {
  const [state, setState] = useState({ data: null, error: null, loading: true })
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let live = true
    setState((s) => ({ ...s, loading: true, error: null }))
    api.get(path)
      .then((data) => live && setState({ data, error: null, loading: false }))
      .catch((e) => live && setState({ data: null, error: e.message, loading: false }))
    return () => { live = false }
  }, [path, tick])
  const reload = useCallback(() => setTick((t) => t + 1), [])
  const setData = useCallback((data) => setState({ data, error: null, loading: false }), [])
  return { ...state, reload, setData }
}
