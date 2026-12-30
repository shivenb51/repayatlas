import { AlertTriangle, Download } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, useApi } from '../api'
import { Bars, TEAL } from '../components/charts'
import FilterBar, { useReportFilters } from '../components/FilterBar'
import { useMeta } from '../components/Layout'
import { Badge, ErrorBox, Formula, Kpi, KpiGrid, Loading, Page, Panel, useToast } from '../components/ui'
import { count, day, inr, pct, short } from '../format'

const sum = (rows, key) => rows.reduce((t, r) => t + r[key], 0)

export default function Agents() {
  const meta = useMeta(), toast = useToast()
  const { search, ...bar } = useReportFilters()
  const { data, error, loading, reload } = useApi(`/agents/performance?${search}`)
  const download = () => api.download(`/reports/agents.csv?${search}`).then((n) => toast(`Downloaded ${n}`)).catch((e) => toast(e.message, true))
  const agents = data?.agents
  const flagged = agents?.filter((a) => a.flag !== 'On track')
  const byLoad = agents && [...agents].sort((a, b) => b.load - a.load)
  return (
    <Page title="Agent performance" intro={`Activity between ${day(bar.filters.from)} and ${day(bar.filters.to)}. Open cases are as of today.`}
      actions={<button className="btn btn-plain" onClick={download}><Download size={16} />Export agents</button>}>
      <FilterBar {...bar} loanType={false} />
      {error ? <ErrorBox message={error} retry={reload} /> : !agents ? <Loading /> : (
        <div className={loading ? 'opacity-60' : ''}>
          <KpiGrid className="mb-4 grid-cols-2 lg:grid-cols-5">
            <Kpi label="Open cases with agents" value={count(sum(agents, 'open_cases'))} sub={`Team capacity is ${sum(agents, 'capacity')}`} />
            <Kpi label="Cases without an agent" value={count(data.queues.unassigned)} sub={data.queues.unassigned ? <Link className="link" to="/cases?queue=unassigned">Oldest: {data.oldest_wait} days. Assign now</Link> : 'Queue is clear'} />
            <Kpi def={meta.kpis.followup_rate} value={pct((100 * sum(agents, 'followups_done')) / sum(agents, 'followups'))} sub={`${count(sum(agents, 'followups_done'))} of ${count(sum(agents, 'followups'))}`} />
            <Kpi def={meta.kpis.resolution_rate} label="Team resolution rate" value={pct((100 * sum(agents, 'resolved')) / sum(agents, 'assigned'))} sub={`${sum(agents, 'resolved')} of ${sum(agents, 'assigned')} assigned cases`} />
            <Kpi label="Recovered by agents" value={short(sum(agents, 'recovered'))} sub="On cases they owned" />
          </KpiGrid>
          {flagged.length > 0 && (
            <div className="mb-4 rounded-lg border border-age-1 bg-rust-soft px-5 py-4 text-ink">
              <h2 className="flex items-center gap-2 font-bold"><AlertTriangle size={17} className="text-age-3" />Bottlenecks to look at</h2>
              <ul className="mt-2 space-y-1">{flagged.map((a) => <li key={a.id}><b>{a.name}</b> has {a.open_cases} open cases against a capacity of {a.capacity} and completed {pct(a.followup_rate)} of follow-ups. <Link className="link" to={`/cases?agent_id=${a.id}`}>See cases</Link></li>)}</ul>
              <p className="mt-2 text-[13px] text-body">Rule: flagged when open cases exceed capacity, or fewer than 80% of follow-ups were completed.</p>
            </div>
          )}
          <Panel className="mb-4" title="Agent comparison" note="Compare with care: agents holding older debt will recover less, whatever their effort.">
            <div className="overflow-x-auto"><table className="table">
              <thead><tr><th>Agent</th><th>Status</th><th className="num">Assigned</th><th className="num">Pending</th><th className="num">Follow-ups done</th><th className="num">Completion</th><th className="num">Resolution rate</th><th className="num">Avg days</th><th className="num">Recovered</th>
                <th className="num"><span className="inline-flex items-center gap-1">Per follow-up <Formula text={meta.kpis.productivity.formula} /></span></th></tr></thead>
              <tbody>{agents.map((a) => (
                <tr key={a.id}><td><Link className="block font-semibold text-ink hover:underline" to={`/cases?agent_id=${a.id}`}>{a.name}</Link><span className="text-[13px] text-muted">{a.region}</span></td><td><Badge value={a.flag} /></td>
                  <td className="num">{a.assigned}</td><td className="num">{a.open_cases}</td><td className="num">{a.followups_done}</td><td className="num">{pct(a.followup_rate)}</td><td className="num">{pct(a.resolution_rate)}</td><td className="num">{a.resolution_days?.toFixed(1) ?? '–'}</td>
                  <td className="num font-semibold text-ink">{inr(a.recovered)}</td><td className="num">{inr(a.productivity)}</td></tr>))}</tbody>
            </table></div>
          </Panel>
          <div className="grid gap-4 xl:grid-cols-2">
            <Panel title="Workload against capacity" note="Open cases as a share of what each agent can handle">
              <ul className="space-y-3">{byLoad.map((a) => (
                <li key={a.id} className="grid grid-cols-[120px_1fr_96px] items-center gap-3"><span className="truncate font-medium text-ink">{a.name}</span>
                  <span className="relative h-3 rounded-sm bg-[#e9eef0]"><span className="absolute inset-y-0 left-0 rounded-sm" style={{ width: `${Math.min(a.load, 125) / 1.25}%`, background: a.load > 100 ? '#a94c17' : TEAL }} /><span className="absolute -inset-y-1 left-[80%] w-px bg-ink" /></span>
                  <span className="text-right">{a.open_cases} of {a.capacity}</span></li>))}</ul>
              <p className="mt-3 text-[13px] text-muted">The vertical line marks full capacity.</p>
            </Panel>
            <Panel title="Amount recovered by agent"><Bars horizontal height={400} data={agents} x="name" format={short} series={[{ key: 'recovered', name: 'Recovered', color: TEAL }]} /></Panel>
          </div>
        </div>
      )}
    </Page>
  )
}
