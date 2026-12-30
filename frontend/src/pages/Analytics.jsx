import { Download } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, useApi } from '../api'
import { AMBER, Bars, IRIS, Lines, TEAL } from '../components/charts'
import FilterBar, { useReportFilters } from '../components/FilterBar'
import { useMeta } from '../components/Layout'
import { Badge, ErrorBox, Kpi, KpiGrid, Loading, Page, Panel, useToast } from '../components/ui'
import { count, day, inr, month, pct, short } from '../format'

const REPORTS = [['kpis', 'KPI summary'], ['monthly', 'Monthly trend'], ['agents', 'Agent performance'], ['cases', 'All cases'], ['borrowers', 'All borrowers']]

function Funnel({ funnel }) {
  return (
    <>
      <ol className="space-y-3">{funnel.stages.map((s, i) => (
        <li key={s.stage} className="grid grid-cols-[116px_1fr] items-center gap-x-3 sm:grid-cols-[130px_1fr] xl:grid-cols-[130px_1fr_250px]">
          <span className="font-medium text-ink">{s.stage}</span>
          <span className="flex items-center gap-2"><span className="h-6 rounded-r bg-teal" style={{ width: `${s.of_all * 0.76}%`, minWidth: 2 }} /><b className="text-ink">{s.cases}</b><span className="text-[13px] text-muted">{pct(s.of_all)}</span></span>
          <span className="col-start-2 text-[13px] text-muted xl:col-start-3 xl:whitespace-nowrap">{i > 0 && s.drop > 0 && <><b className="font-semibold text-age-3">{s.drop} left:</b> {s.drop_paid} paid anyway, {s.drop_open} still unpaid</>}</span>
        </li>))}</ol>
      <p className="mt-4 rounded-md bg-canvas px-4 py-3">{funnel.resolved} cases were resolved in total. <b className="text-ink">{funnel.resolved_outside_funnel}</b> of them skipped a step, for example by paying before anyone reached them, so the funnel shows how agents work, not every way a case can end.</p>
    </>
  )
}

export default function Analytics() {
  const meta = useMeta(), toast = useToast()
  const { search, ...bar } = useReportFilters()
  const { data, error, loading, reload } = useApi(`/analytics?${search}`)
  const download = (name) => api.download(`/reports/${name}.csv?${['cases', 'borrowers'].includes(name) ? '' : search}`).then((n) => toast(`Downloaded ${n}`)).catch((e) => toast(e.message, true))
  const k = data?.kpis
  return (
    <Page title="Product analytics" intro={`Cases opened between ${day(bar.filters.from)} and ${day(bar.filters.to)}, and what happened to them.`}>
      <FilterBar {...bar} />
      {error ? <ErrorBox message={error} retry={reload} /> : !data ? <Loading /> : (
        <div className={`space-y-4 ${loading ? 'opacity-60' : ''}`}>
          <Panel title="What to act on" note="Written by simple rules from the numbers below. The data is synthetic, so treat these as examples, not findings.">
            <ul className="grid gap-x-8 gap-y-5 md:grid-cols-2">{data.observations.map((o) => (
              <li key={o.title} className="border-l-2 border-teal pl-4"><p className="font-bold text-ink">{o.title}</p><p className="mt-0.5">{o.detail}</p>
                <p className="mt-1">{o.link === '/analytics' ? <span className="font-semibold text-ink">{o.action}</span> : <Link className="link" to={o.link}>{o.action}</Link>}</p></li>))}</ul>
          </Panel>
          <KpiGrid className="grid-cols-2 md:grid-cols-3 xl:grid-cols-6">
            <Kpi def={meta.kpis.completion_rate} label="EMI completion" value={pct(k.completion_rate)} sub={`${pct(k.on_time_rate)} on time`} />
            <Kpi def={meta.kpis.followup_rate} label="Follow-ups done" value={pct(k.followup_rate)} sub={`${count(k.followups_done)} of ${count(k.followups)}`} />
            <Kpi def={meta.kpis.promise_kept_rate} value={pct(k.promise_kept_rate)} sub={`${k.kept} kept, ${k.broken} broken`} />
            <Kpi def={meta.kpis.resolution_rate} value={pct(k.resolution_rate)} sub={`${k.opened_resolved} of ${k.opened} cases`} />
            <Kpi def={meta.kpis.resolution_days} value={k.resolution_days == null ? '–' : `${k.resolution_days} days`} sub="Average, opened to cleared" />
            <Kpi def={meta.kpis.productivity} value={inr(k.productivity)} sub="Team, per follow-up" />
          </KpiGrid>
          <Panel title="Repayment funnel" note="Each step counts only cases that also passed the steps before it"><Funnel funnel={data.funnel} /></Panel>
          <div className="grid gap-4 xl:grid-cols-2">
            <Panel title="Recovery rate by month" note="Recovered in the month ÷ everything that was overdue at any point in the month">
              <Lines data={data.trend.map((t) => ({ ...t, label: month(t.month) }))} x="label" format={pct} tick={(v) => `${v}%`} domain={[0, 'auto']} series={[{ key: 'recovery_rate', name: 'Recovery rate', color: TEAL }]} />
            </Panel>
            <Panel title="Follow-up effectiveness by channel" note="Paid within 7 days shows what followed the contact. It is not proof of cause.">
              <Bars data={data.channels} x="channel" format={pct} tick={(v) => `${v}%`} series={[{ key: 'reached_rate', name: 'Borrower reached', color: IRIS }, { key: 'paid_rate', name: 'Paid within 7 days', color: TEAL }]} />
            </Panel>
            <Panel title="Repayment completion by loan type" note="Share of EMIs due in the period">
              <Bars horizontal stacked height={330} labelWidth={150} data={data.completion} x="loan_type" format={pct} tick={(v) => `${v}%`} domain={[0, 100]} series={[{ key: 'on_time', name: 'Paid on time', color: TEAL }, { key: 'late', name: 'Paid late', color: AMBER }, { key: 'unpaid', name: 'Still unpaid', color: '#a94c17' }]} />
            </Panel>
            <Panel title="Agent productivity" note="Rupees recovered per completed follow-up, all loan types">
              <Bars horizontal height={330} data={[...data.agents].sort((a, b) => b.productivity - a.productivity)} x="name" format={short} series={[{ key: 'productivity', name: 'Recovered per follow-up', color: TEAL }]} />
            </Panel>
          </div>
          <Panel title="Borrower segments" note={`Rules use days past due and the last 6 EMIs, as of ${day(bar.filters.to)}`}>
            <div className="overflow-x-auto"><table className="table"><thead><tr><th>Segment</th><th className="num">Borrowers</th><th className="num">Share</th><th className="num">Outstanding</th><th className="num">Overdue</th><th>Rule</th><th>Suggested action</th></tr></thead>
              <tbody>{data.segments.map((s) => <tr key={s.segment}><td><Link to={`/borrowers?segment=${encodeURIComponent(s.segment)}`}><Badge value={s.segment} /></Link></td><td className="num font-semibold text-ink">{count(s.borrowers)}</td><td className="num">{pct(s.share)}</td><td className="num">{inr(s.outstanding)}</td><td className="num">{inr(s.overdue)}</td>
                <td className="min-w-64 whitespace-normal!">{s.rule}</td><td className="min-w-52 whitespace-normal!">{s.action}</td></tr>)}</tbody></table></div>
          </Panel>
          <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
            <Panel title="How each KPI is calculated">
              <dl className="divide-y divide-line">{Object.values(meta.kpis).map((d) => <div key={d.label} className="grid gap-1 py-2.5 sm:grid-cols-[210px_1fr]"><dt className="font-semibold text-ink">{d.label}</dt><dd>{d.formula}</dd></div>)}</dl>
            </Panel>
            <Panel title="CSV reports" note="The first three use the filters above"><ul className="space-y-2">{REPORTS.map(([name, label]) => <li key={name}><button className="btn btn-plain w-full justify-between" onClick={() => download(name)}>{label}<Download size={16} /></button></li>)}</ul></Panel>
          </div>
        </div>
      )}
    </Page>
  )
}
