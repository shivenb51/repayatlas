import { Download } from 'lucide-react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, query, useApi } from '../api'
import { useMeta, useUser } from '../components/Layout'
import { Badge, Dpd, Empty, ErrorBox, Loading, Page, Pagination, Select, useToast } from '../components/ui'
import { caseCode, dayTime, inr, short } from '../format'
import { SearchBox } from './Borrowers'

const STAGES = [['new', 'New'], ['assigned', 'Assigned'], ['contacted', 'Contacted'], ['promised', 'Promised'], ['escalated', 'Escalated'], ['resolved', 'Resolved']]
const QUEUES = [['open', 'All open'], ['unassigned', 'Needs an agent'], ['today', 'Follow-up today'], ['late', 'Follow-up late'], ['all', 'Open and resolved']]

export default function Cases() {
  const meta = useMeta(), user = useUser(), toast = useToast(), navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const f = Object.fromEntries(['queue', 'status', 'agent_id', 'priority', 'search'].map((k) => [k, params.get(k) || '']))
  const page = Number(params.get('page') || 1)
  const update = (changes) => setParams(query({ ...f, ...changes }), { replace: true })
  const list = useApi(`/cases?${query({ ...f, page })}`)
  const summary = useApi('/cases/summary')
  const { data, error, loading } = list
  const download = () => api.download('/reports/cases.csv').then((n) => toast(`Downloaded ${n}`)).catch((e) => toast(e.message, true))
  return (
    <Page title={user.role === 'agent' ? 'My cases' : 'Collection cases'} intro="A case opens when an EMI is 5 days late and closes only when nothing is overdue."
      actions={<button className="btn btn-plain" onClick={download}><Download size={16} />Export all cases</button>}>
      {summary.data && (
        <div className="panel mb-5 grid grid-cols-2 overflow-hidden sm:grid-cols-3 xl:grid-cols-6">
          {STAGES.map(([key, label]) => {
            const s = summary.data.stages[key] ?? { cases: 0, overdue: 0 }, on = f.status === key
            return (
              <button key={key} aria-pressed={on} onClick={() => update({ status: on ? '' : key, queue: '' })}
                className={`border-r border-b border-line px-4 py-3.5 text-left last:border-r-0 xl:border-b-0 ${on ? 'bg-pine text-white' : 'hover:bg-canvas'}`}>
                <span className="block text-[13px] font-medium">{label}</span>
                <span className={`block text-2xl font-bold ${on ? '' : 'text-ink'}`}>{s.cases}</span>
                <span className={`text-[13px] ${on ? 'text-white/80' : 'text-muted'}`}>{key === 'resolved' ? 'dues cleared' : `${short(s.overdue)} overdue`}</span>
              </button>
            )
          })}
        </div>
      )}
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <SearchBox value={f.search} onChange={(search) => update({ search })} placeholder="Name, borrower ID or case ID" />
        <Select label="Work queue" value={f.status ? 'all' : f.queue || 'open'} options={QUEUES.map(([k, l]) => [k, summary.data ? `${l} (${summary.data.queues[k]})` : l])} onChange={(queue) => update({ queue, status: '' })} />
        <Select label="Priority" value={f.priority} all="Any priority" options={['High', 'Medium', 'Low']} onChange={(priority) => update({ priority })} />
        {user.role === 'manager' && <Select label="Agent" value={f.agent_id} all="All agents" options={meta.agents.map((a) => [String(a.id), a.name])} onChange={(agent_id) => update({ agent_id })} />}
        {Object.values(f).some(Boolean) && <button className="btn text-teal-dark hover:underline" onClick={() => setParams({}, { replace: true })}>Reset filters</button>}
      </div>
      {error ? <ErrorBox message={error} retry={list.reload} /> : !data ? <Loading /> : (
        <div className={`panel overflow-hidden ${loading ? 'opacity-60' : ''}`}>
          {data.total === 0 ? <Empty title="No cases here">This queue is clear. Choose another queue or reset the filters.</Empty> : <>
            <div className="overflow-x-auto"><table className="table">
              <thead><tr><th>Case</th><th>Borrower</th><th className="num">Overdue</th><th>Days past due</th><th>Priority</th><th>Stage</th><th>Agent</th><th>Next follow-up</th></tr></thead>
              <tbody>{data.rows.map((c) => (
                <tr key={c.id} className="cursor-pointer hover:bg-canvas" onClick={() => navigate(`/cases/${c.id}`)}>
                  <td><Link className="link" to={`/cases/${c.id}`} onClick={(e) => e.stopPropagation()}>{caseCode(c.id)}</Link></td>
                  <td><span className="block font-semibold text-ink">{c.name}</span><span className="text-[13px] text-muted">{c.code}, {c.loan_type}</span></td>
                  <td className="num font-semibold text-ink">{c.status === 'resolved' ? '–' : inr(c.overdue)}</td><td>{c.status === 'resolved' ? '–' : <Dpd days={c.dpd} />}</td>
                  <td>{c.status === 'resolved' ? '–' : <Badge value={c.priority} />}</td><td><Badge value={c.status} /></td><td>{c.agent ?? <span className="font-medium text-age-3">Unassigned</span>}</td>
                  <td>{c.next_at ? <span className={c.next_late ? 'font-medium text-age-3' : ''}>{c.next_channel}, {dayTime(c.next_at)}{c.next_late && ' (late)'}</span> : <span className="text-muted">None planned</span>}</td>
                </tr>))}</tbody>
            </table></div>
            <Pagination {...data} noun="case" onPage={(p) => update({ page: p })} />
          </>}
        </div>
      )}
    </Page>
  )
}
