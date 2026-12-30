import { ArrowDown, ArrowUp, Download, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, query, useApi } from '../api'
import { useMeta, useUser } from '../components/Layout'
import { Badge, Dpd, Empty, ErrorBox, Loading, Page, Pagination, Select, useToast } from '../components/ui'
import { inr } from '../format'

const COLUMNS = [['code', 'Borrower'], [null, 'Loan type'], ['principal', 'Loan amount', 1], ['outstanding', 'Outstanding', 1], ['emi', 'EMI', 1],
  ['overdue', 'Overdue', 1], ['dpd', 'Days past due'], [null, 'Status'], [null, 'Segment'], [null, 'Agent']]

/** Search box that waits until typing pauses before it asks the API. */
export function SearchBox({ value, onChange, placeholder }) {
  const [text, setText] = useState(value)
  useEffect(() => setText(value), [value])
  useEffect(() => {
    if (text === value) return
    const timer = setTimeout(() => onChange(text), 300)
    return () => clearTimeout(timer)
  }, [text]) // eslint-disable-line
  return (
    <label className="flex min-w-56 flex-1 flex-col gap-1"><span className="text-[13px] font-medium text-body">Search</span>
      <span className="relative"><Search size={16} className="absolute top-2.5 left-2.5 text-muted" />
        <input type="search" className="input pl-8" placeholder={placeholder} value={text} onChange={(e) => setText(e.target.value)} /></span></label>
  )
}

export default function Borrowers() {
  const meta = useMeta(), user = useUser(), toast = useToast(), navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const f = Object.fromEntries(['search', 'loan_type', 'repayment_status', 'segment', 'bucket', 'agent_id'].map((k) => [k, params.get(k) || '']))
  const sort = params.get('sort') || 'dpd', order = params.get('order') || 'desc', page = Number(params.get('page') || 1)
  const update = (changes) => setParams(query({ ...f, sort, order, ...changes }), { replace: true })
  const { data, error, loading, reload } = useApi(`/borrowers?${query({ ...f, sort, order, page })}`)
  const download = () => api.download(`/reports/borrowers.csv?${query({ ...f, sort, order })}`).then((n) => toast(`Downloaded ${n}`)).catch((e) => toast(e.message, true))
  return (
    <Page title="Borrowers" intro={user.role === 'agent' ? 'Borrowers whose open case is assigned to you.' : 'Every borrower, sorted by days past due.'}
      actions={<button className="btn btn-plain" onClick={download}><Download size={16} />Export this list</button>}>
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <SearchBox value={f.search} onChange={(search) => update({ search })} placeholder="Name, borrower ID or city" />
        <Select label="Loan type" value={f.loan_type} all="All loan types" options={meta.loan_types} onChange={(v) => update({ loan_type: v })} />
        <Select label="Repayment status" value={f.repayment_status} all="All statuses" options={['Current', 'Overdue', 'NPA', 'Closed']} onChange={(v) => update({ repayment_status: v })} />
        <Select label="Days past due" value={f.bucket} all="Any" options={meta.buckets} onChange={(v) => update({ bucket: v })} />
        <Select label="Segment" value={f.segment} all="All segments" options={Object.keys(meta.segments)} onChange={(v) => update({ segment: v })} />
        {user.role === 'manager' && <Select label="Agent" value={f.agent_id} all="All agents" options={meta.agents.map((a) => [String(a.id), a.name])} onChange={(v) => update({ agent_id: v })} />}
        {Object.values(f).some(Boolean) && <button className="btn text-teal-dark hover:underline" onClick={() => setParams({}, { replace: true })}>Reset filters</button>}
      </div>
      {f.segment && meta.segments[f.segment] && <p className="mb-4 rounded-md bg-iris-soft px-4 py-2.5 text-ink"><b>{f.segment}:</b> {meta.segments[f.segment].rule}. Suggested action: {meta.segments[f.segment].action.toLowerCase()}.</p>}
      {error ? <ErrorBox message={error} retry={reload} /> : !data ? <Loading /> : (
        <div className={`panel overflow-hidden ${loading ? 'opacity-60' : ''}`}>
          {data.total === 0 ? <Empty title="No borrowers match">Change or reset the filters to see more.</Empty> : <>
            <div className="overflow-x-auto"><table className="table">
              <thead><tr>{COLUMNS.map(([key, label, num]) => (
                <th key={label} className={num ? 'num' : ''} aria-sort={sort === key ? (order === 'asc' ? 'ascending' : 'descending') : undefined}>
                  {key ? <button className="inline-flex items-center gap-1 font-semibold hover:text-ink" onClick={() => update({ sort: key, order: sort === key && order === 'desc' ? 'asc' : 'desc' })}>
                    {label}{sort === key && (order === 'asc' ? <ArrowUp size={14} /> : <ArrowDown size={14} />)}</button> : label}
                </th>))}</tr></thead>
              <tbody>{data.rows.map((b) => (
                <tr key={b.code} className="cursor-pointer hover:bg-canvas" onClick={() => navigate(`/borrowers/${b.code}`)}>
                  <td><Link to={`/borrowers/${b.code}`} onClick={(e) => e.stopPropagation()} className="block font-semibold text-ink hover:underline">{b.name}</Link><span className="text-[13px] text-muted">{b.code}, {b.city}</span></td>
                  <td>{b.loan_type}</td><td className="num">{inr(b.principal)}</td><td className="num">{inr(b.outstanding)}</td><td className="num">{inr(b.emi)}</td>
                  <td className="num font-semibold text-ink">{b.overdue ? inr(b.overdue) : '–'}</td><td><Dpd days={b.dpd} /></td>
                  <td><Badge value={b.repayment_status} /></td><td><Badge value={b.segment} /></td><td>{b.agent ?? <span className="text-muted">{b.case_id ? 'Unassigned' : '–'}</span>}</td>
                </tr>))}</tbody>
            </table></div>
            <Pagination {...data} noun="borrower" onPage={(p) => update({ page: p })} />
          </>}
        </div>
      )}
    </Page>
  )
}
