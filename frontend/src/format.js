const rupees = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })

/** Full amount: ₹1,24,500 */
export const inr = (n) => (n == null ? '–' : rupees.format(n))

/** Short amount for cards and axes: ₹46.1 L, ₹12.7 Cr */
export function short(n) {
  if (n == null) return '–'
  const abs = Math.abs(n)
  if (abs >= 1e7) return `₹${(n / 1e7).toFixed(1)} Cr`
  if (abs >= 1e5) return `₹${(n / 1e5).toFixed(1)} L`
  if (abs >= 1e3) return `₹${(n / 1e3).toFixed(abs >= 1e4 ? 0 : 1)}k`
  return `₹${Math.round(n)}`
}

export const pct = (n) => (n == null ? '–' : `${n.toFixed(1)}%`)
export const count = (n) => (n == null ? '–' : n.toLocaleString('en-IN'))

export const day = (value) =>
  value ? new Date(`${value.slice(0, 10)}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '–'
export const dayTime = (value) => (value ? `${day(value)}, ${value.slice(11, 16)}` : '–')
export const month = (value) =>
  new Date(`${value}-01T00:00:00`).toLocaleDateString('en-IN', { month: 'short' })

export const shiftDays = (iso, days) => {
  const d = new Date(`${iso}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() + days)
  return d.toISOString().slice(0, 10)
}
export const caseCode = (id) => `CS-${id}`

export const BUCKET_COLORS = { Current: '#00897b', '1-30': '#e89a5b', '31-60': '#d06f2c', '61-90': '#a94c17', '90+': '#702f0e' }
export const bucketOf = (dpd) => (dpd === 0 ? 'Current' : dpd <= 30 ? '1-30' : dpd <= 60 ? '31-60' : dpd <= 90 ? '61-90' : '90+')
