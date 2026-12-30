import { useSearchParams } from 'react-router-dom'
import { query } from '../api'
import { shiftDays } from '../format'
import { useMeta } from './Layout'
import { Select } from './ui'

const DEFAULT_FROM = '2026-07-01'

/** Filters live in the URL, so a filtered view can be bookmarked or shared. */
export function useReportFilters() {
  const meta = useMeta()
  const [params, setParams] = useSearchParams()
  const filters = {
    from: params.get('from') || DEFAULT_FROM, to: params.get('to') || meta.as_of,
    loan_type: params.get('loan_type') || '', repayment_status: params.get('repayment_status') || '',
  }
  const update = (changes) => setParams(query({ ...filters, ...changes }), { replace: true })
  return { filters, update, reset: () => setParams({}, { replace: true }), search: query(filters) }
}

export default function FilterBar({ filters, update, reset, status = false, loanType = true }) {
  const meta = useMeta()
  const presets = {
    'Last 30 days': shiftDays(meta.as_of, -29), 'Last 90 days': shiftDays(meta.as_of, -89),
    'Last 6 months': DEFAULT_FROM, 'Full year 2026': meta.data_start,
  }
  const active = filters.to === meta.as_of ? Object.keys(presets).find((k) => presets[k] === filters.from) : null
  const changed = active !== 'Last 6 months' || filters.loan_type || filters.repayment_status
  return (
    <div className="mb-5 flex flex-wrap items-end gap-3">
      <Select label="Period" value={active || 'Custom'} options={[...Object.keys(presets), ...(active ? [] : ['Custom'])]}
        onChange={(name) => presets[name] && update({ from: presets[name], to: meta.as_of })} />
      <label className="flex flex-col gap-1"><span className="text-[13px] font-medium text-body">From</span>
        <input type="date" className="input" min={meta.data_start} max={filters.to} value={filters.from}
          onChange={(e) => e.target.value && update({ from: e.target.value })} /></label>
      <label className="flex flex-col gap-1"><span className="text-[13px] font-medium text-body">To</span>
        <input type="date" className="input" min={filters.from} max={meta.as_of} value={filters.to}
          onChange={(e) => e.target.value && update({ to: e.target.value })} /></label>
      {loanType && <Select label="Loan type" value={filters.loan_type} all="All loan types" options={meta.loan_types} onChange={(loan_type) => update({ loan_type })} />}
      {status && <Select label="Repayment status" value={filters.repayment_status} all="All statuses" options={['Current', 'Overdue', 'NPA', 'Closed']}
        onChange={(repayment_status) => update({ repayment_status })} />}
      {changed && <button className="btn text-teal-dark hover:underline" onClick={reset}>Reset filters</button>}
    </div>
  )
}
