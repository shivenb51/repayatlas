import { AlertCircle, CheckCircle2, ChevronLeft, ChevronRight, Info, X } from 'lucide-react'
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { BUCKET_COLORS, bucketOf } from '../format'

export function Page({ title, intro, actions, children }) {
  return (
    <div className="mx-auto max-w-[1360px] px-4 py-6 sm:px-7">
      <header className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-[26px] leading-tight font-bold tracking-[-0.015em]">{title}</h1>
          {intro && <p className="mt-1 text-muted">{intro}</p>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </header>
      {children}
    </div>
  )
}

export function Panel({ title, note, action, className = '', children }) {
  return (
    <section className={`panel min-w-0 p-5 ${className}`}>
      {title && (
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-bold">{title}</h2>
            {note && <p className="mt-0.5 text-[13px] text-muted">{note}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

/** Small "i" button that explains how a number is calculated. Works with hover, focus and tap. */
export function Formula({ text }) {
  return (
    <span className="group relative inline-flex align-middle">
      <button type="button" aria-label={`How this is calculated: ${text}`} className="text-muted hover:text-ink"><Info size={14} /></button>
      <span role="tooltip" className="pointer-events-none absolute top-6 left-1/2 z-30 hidden w-60 -translate-x-1/2 rounded-md bg-ink px-3 py-2 text-[13px] leading-snug font-normal text-white group-focus-within:block group-hover:block">
        {text}
      </span>
    </span>
  )
}

export function Kpi({ def, label, value, sub, delta }) {
  return (
    <div className="min-w-0 bg-white p-4" data-testid={`kpi-${label ?? def?.label}`}>
      <div className="flex items-center gap-1.5 text-[13px] font-medium text-body">
        {label ?? def?.label} {def && <Formula text={def.formula} />}
      </div>
      <div className="mt-1.5 text-[25px] leading-none font-bold tracking-[-0.02em] text-ink">{value}</div>
      <div className="mt-2 min-h-5 text-[13px] text-muted">{delta ?? sub}</div>
    </div>
  )
}

/** One bordered block of KPIs, separated by hairlines. */
export const KpiGrid = ({ children, className = '' }) => (
  <div className={`grid gap-px overflow-visible rounded-lg border border-line bg-line [&>*:first-child]:rounded-l-lg [&>*:last-child]:rounded-r-lg ${className}`}>{children}</div>
)

const TONES = {
  teal: 'bg-teal-soft text-teal-dark', iris: 'bg-iris-soft text-[#3a4ba6]', rust: 'bg-rust-soft text-[#8f3f12]',
  dark: 'bg-age-4 text-white', gray: 'bg-[#e9eef0] text-body',
}
const BADGES = {
  Current: 'teal', Overdue: 'rust', NPA: 'dark', Closed: 'gray',
  Reliable: 'teal', Irregular: 'iris', 'Early overdue': 'rust', 'At risk': 'rust', Critical: 'dark',
  new: ['gray', 'New'], assigned: ['iris', 'Assigned'], contacted: ['iris', 'Contacted'], promised: ['teal', 'Promised'],
  escalated: ['dark', 'Escalated'], resolved: ['teal', 'Resolved'],
  open: ['iris', 'Open'], kept: ['teal', 'Kept'], broken: ['rust', 'Broken'],
  pending: ['iris', 'Pending'], completed: ['teal', 'Completed'], missed: ['rust', 'Missed'],
  High: 'dark', Medium: 'rust', Low: 'gray',
  'On time': 'teal', Late: 'rust', 'Part paid': 'rust', Unpaid: 'dark', Upcoming: 'gray',
  'On track': 'teal', 'Over capacity': 'dark', 'Falling behind': 'rust',
}
export function Badge({ value }) {
  const [tone, label] = [BADGES[value] ?? 'gray'].flat()
  return <span className={`inline-flex h-6 items-center rounded px-2 text-[13px] font-semibold whitespace-nowrap ${TONES[tone]}`}>{label ?? value}</span>
}

/** Days past due, coloured with the same ageing scale as the dashboard strip. */
export const Dpd = ({ days }) => (
  <span className="inline-flex items-center gap-2 font-semibold text-ink">
    <span className="h-4 w-1.5 rounded-sm" style={{ background: BUCKET_COLORS[bucketOf(days)] }} />{days}
  </span>
)

export const Field = ({ label, hint, children }) => (
  <label className="block">
    <span className="mb-1 block text-[13px] font-semibold text-ink">{label}</span>
    {children}
    {hint && <span className="mt-1 block text-[13px] text-muted">{hint}</span>}
  </label>
)

export function Select({ label, value, onChange, options, all }) {
  return (
    <label className="flex min-w-0 flex-col gap-1">
      <span className="text-[13px] font-medium text-body">{label}</span>
      <select className="input min-w-36" value={value} onChange={(e) => onChange(e.target.value)}>
        {all && <option value="">{all}</option>}
        {options.map((o) => { const [v, l] = Array.isArray(o) ? o : [o, o]; return <option key={v} value={v}>{l}</option> })}
      </select>
    </label>
  )
}

export const ErrorBox = ({ message, retry }) => (
  <div role="alert" className="panel flex flex-wrap items-center gap-3 border-age-2 p-4 text-ink">
    <AlertCircle size={18} className="text-age-3" /> <span className="flex-1">{message}</span>
    {retry && <button className="btn btn-plain" onClick={retry}>Try again</button>}
  </div>
)
export const Loading = () => (
  <div role="status" aria-label="Loading" className="space-y-4">
    {[96, 128, 300].map((h) => <div key={h} className="panel animate-pulse bg-white/70" style={{ height: h }} />)}
  </div>
)
export const Empty = ({ title, children }) => (
  <div className="px-4 py-14 text-center"><p className="font-semibold text-ink">{title}</p><p className="mt-1 text-muted">{children}</p></div>
)

export function Pagination({ page, pages, total, noun, onPage }) {
  return (
    <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-3">
      <span className="text-muted">{total.toLocaleString('en-IN')} {noun}{total === 1 ? '' : 's'}</span>
      <div className="flex items-center gap-2">
        <button className="btn btn-plain px-2" aria-label="Previous page" disabled={page <= 1} onClick={() => onPage(page - 1)}><ChevronLeft size={16} /></button>
        <span className="min-w-24 text-center">Page {page} of {pages}</span>
        <button className="btn btn-plain px-2" aria-label="Next page" disabled={page >= pages} onClick={() => onPage(page + 1)}><ChevronRight size={16} /></button>
      </div>
    </div>
  )
}

/** Modal form. Shows the API's message if the save is refused, and stays open so nothing typed is lost. */
export function FormDialog({ title, submit, onSubmit, onClose, children }) {
  const ref = useRef(null)
  const [state, setState] = useState({ busy: false, error: null })
  useEffect(() => { ref.current?.showModal() }, [])
  const save = async (event) => {
    event.preventDefault()
    setState({ busy: true, error: null })
    try { await onSubmit() } catch (e) { setState({ busy: false, error: e.message }) }
  }
  return (
    <dialog ref={ref} onClose={onClose} className="m-auto w-[min(460px,calc(100vw-32px))] rounded-lg p-0 text-body">
      <form noValidate onSubmit={save}>
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <h2 className="text-lg font-bold">{title}</h2>
          <button type="button" aria-label="Close" className="text-muted hover:text-ink" onClick={onClose}><X size={18} /></button>
        </div>
        <div className="space-y-4 px-5 py-5">
          {children}
          {state.error && <p role="alert" className="flex gap-2 rounded-md bg-rust-soft px-3 py-2 text-[#7a340d]"><AlertCircle size={16} className="mt-0.5 shrink-0" />{state.error}</p>}
        </div>
        <div className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <button type="button" className="btn btn-plain" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={state.busy}>{submit}</button>
        </div>
      </form>
    </dialog>
  )
}

const ToastContext = createContext(() => {})
export const useToast = () => useContext(ToastContext)
export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null)
  const show = useCallback((message, bad = false) => setToast({ message, bad, id: Math.random() }), [])
  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), 4500)
    return () => clearTimeout(timer)
  }, [toast])
  return (
    <ToastContext.Provider value={show}>
      {children}
      <div aria-live="polite" className="fixed right-5 bottom-5 z-50">
        {toast && (
          <div className="flex max-w-sm items-center gap-2.5 rounded-md bg-ink px-4 py-3 font-medium text-white">
            {toast.bad ? <AlertCircle size={17} className="text-age-1" /> : <CheckCircle2 size={17} className="text-[#5fd0c1]" />}{toast.message}
          </div>
        )}
      </div>
    </ToastContext.Provider>
  )
}
