import { Download, TrendingDown, TrendingUp } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, query, useApi } from '../api'
import { Bars, Lines, RUST, SLATE, TEAL } from '../components/charts'
import FilterBar, { useReportFilters } from '../components/FilterBar'
import { useMeta } from '../components/Layout'
import { ErrorBox, Kpi, KpiGrid, Loading, Page, Panel, useToast } from '../components/ui'
import { BUCKET_COLORS, count, day, inr, month, pct, short } from '../format'

/** Change against the previous period of the same length. Green or rust depends on which direction is good. */
function Delta({ now, before, points, goodWhenUp = true }) {
  if (now == null || !before) return null
  const change = points ? now - before : (100 * (now - before)) / before
  const Icon = change >= 0 ? TrendingUp : TrendingDown
  return (
    <span className={`inline-flex items-center gap-1 font-medium whitespace-nowrap ${change >= 0 === goodWhenUp ? 'text-teal-dark' : 'text-age-3'}`}>
      <Icon size={14} />{change >= 0 ? '+' : '−'}{Math.abs(change).toFixed(1)}{points ? ' pts' : '%'}<span className="font-normal text-muted">vs prior</span>
    </span>
  )
}

/** The signature element: the whole book on one line, from paid-up to 90+ days late. */
function AgeingStrip({ rows, loanType, today }) {
  const link = (bucket) => `/borrowers?${query({ bucket, loan_type: loanType })}`
  const total = rows.reduce((sum, r) => sum + r.outstanding, 0)
  return (
    <Panel className="mb-4" title="Delinquency ageing" note={`Principal outstanding by days past due. Select a band to see ${today ? 'the borrowers in it' : 'who is in it today'}.`}>
      {total === 0 ? <p className="text-muted">No open loans match these filters.</p> : <>
        <div className="flex h-9 gap-0.5 overflow-hidden rounded-md">
          {rows.filter((r) => r.outstanding > 0).map((r) => (
            <Link key={r.bucket} to={link(r.bucket)} title={`${r.bucket}: ${inr(r.outstanding)}`} aria-label={`${r.bucket} days past due, ${inr(r.outstanding)}`}
              className="min-w-1.5 hover:opacity-85" style={{ flexGrow: r.outstanding, background: BUCKET_COLORS[r.bucket] }} />
          ))}
        </div>
        <div className="mt-4 grid grid-cols-2 gap-x-4 gap-y-4 sm:grid-cols-3 lg:grid-cols-5">
          {rows.map((r) => (
            <Link key={r.bucket} to={link(r.bucket)} className="group">
              <span className="flex items-center gap-2 font-semibold text-ink group-hover:underline"><span className="h-3 w-3 rounded-sm" style={{ background: BUCKET_COLORS[r.bucket] }} />{r.bucket === 'Current' ? 'Current' : `${r.bucket} days`}</span>
              <span className="mt-1 block text-lg font-bold text-ink">{pct((100 * r.outstanding) / total)}</span>
              <span className="block text-[13px] text-muted">{count(r.borrowers)} borrowers, {short(r.outstanding)}</span>
            </Link>
          ))}
        </div>
      </>}
    </Panel>
  )
}

export default function Dashboard() {
  const meta = useMeta()
  const toast = useToast()
  const { search, ...bar } = useReportFilters()
  const { data, error, loading, reload } = useApi(`/dashboard?${search}`)
  const exportKpis = () => api.download(`/reports/kpis.csv?${search}`).then((name) => toast(`Downloaded ${name}`)).catch((e) => toast(e.message, true))
  const k = data?.kpis, p = data?.previous
  const trend = data?.trend.map((t) => ({ ...t, label: month(t.month) }))
  return (
    <Page title="Collections dashboard" intro={`Balances as of ${day(bar.filters.to)}. Recovery between ${day(bar.filters.from)} and ${day(bar.filters.to)}.${data?.previous_period ? ` Changes compare with ${day(data.previous_period[0])} to ${day(data.previous_period[1])}.` : ''}`}
      actions={<button className="btn btn-plain" onClick={exportKpis}><Download size={16} />Export KPIs</button>}>
      <FilterBar {...bar} status />
      {error ? <ErrorBox message={error} retry={reload} /> : !data ? <Loading /> : (
        <div className={loading ? 'opacity-60' : ''}>
          <KpiGrid className="mb-4 grid-cols-2 md:grid-cols-3 xl:grid-cols-6">
            <Kpi def={meta.kpis.total_portfolio} value={short(k.total_portfolio)} sub="Principal disbursed" />
            <Kpi def={meta.kpis.outstanding} value={short(k.outstanding)} sub={`PAR 30 is ${pct(k.par30)}`} />
            <Kpi def={meta.kpis.overdue} value={short(k.overdue)} delta={<Delta now={k.overdue} before={p?.overdue} goodWhenUp={false} />} sub="Past its due date" />
            <Kpi def={meta.kpis.recovered} value={short(k.recovered)} delta={<Delta now={k.recovered} before={p?.recovered} />} />
            <Kpi def={meta.kpis.recovery_rate} value={pct(k.recovery_rate)} delta={<Delta now={k.recovery_rate} before={p?.recovery_rate} points />} />
            <Kpi def={meta.kpis.active_borrowers} value={count(k.active_borrowers)} sub="With a loan still open" />
          </KpiGrid>
          <AgeingStrip rows={data.ageing} loanType={bar.filters.loan_type} today={bar.filters.to === meta.as_of} />
          <div className="mb-4 grid gap-4 xl:grid-cols-2">
            <Panel title="Repayment trend" note="EMIs falling due each month against all money collected. The axis does not start at zero.">
              <Lines data={trend} x="label" format={short} domain={[(min) => Math.floor((min * 0.85) / 1e5) * 1e5, 'auto']} series={[{ key: 'due', name: 'EMIs due', color: SLATE, dashed: true }, { key: 'collected', name: 'Collected', color: TEAL }]} />
            </Panel>
            <Panel title="Recovery against overdue balance" note="Overdue money recovered in the month, and what was still overdue at month end">
              <Bars data={trend} x="label" format={short} series={[{ key: 'recovered', name: 'Recovered', color: TEAL }, { key: 'overdue', name: 'Overdue at month end', color: RUST }]} />
            </Panel>
          </div>
          <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
            <Panel title="Risk by loan type">
              <div className="overflow-x-auto"><table className="table">
                <thead><tr><th>Loan type</th><th className="num">Borrowers</th><th className="num">Outstanding</th><th className="num">Overdue</th><th className="num">PAR 30</th></tr></thead>
                <tbody>{data.loan_types.map((t) => (
                  <tr key={t.loan_type}><td className="font-semibold text-ink">{t.loan_type}</td><td className="num">{count(t.borrowers)}</td><td className="num">{inr(t.outstanding)}</td><td className="num">{inr(t.overdue)}</td>
                    <td className="num font-semibold text-ink">{pct(t.par30)}</td></tr>))}</tbody>
              </table></div>
            </Panel>
            <Panel title="How the overdue balance moved" note="These four numbers always reconcile">
              <dl className="divide-y divide-line">
                {[['Overdue at the start', k.opening_overdue], ['Became overdue', k.newly_overdue], ['Recovered', -k.recovered], ['Overdue at the end', k.overdue]].map(([label, value], i) => (
                  <div key={label} className={`flex justify-between py-2.5 ${i === 3 ? 'font-bold text-ink' : ''}`}><dt>{i === 1 ? '+ ' : i === 2 ? '− ' : i === 3 ? '= ' : ''}{label}</dt><dd className="font-semibold text-ink">{inr(Math.abs(value))}</dd></div>
                ))}
              </dl>
            </Panel>
          </div>
        </div>
      )}
    </Page>
  )
}
