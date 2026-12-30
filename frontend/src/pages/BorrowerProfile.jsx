import { ChevronLeft } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, useApi } from '../api'
import { useMeta, useUser } from '../components/Layout'
import { Badge, ErrorBox, Kpi, KpiGrid, Loading, Page, Panel, useToast } from '../components/ui'
import { BUCKET_COLORS, bucketOf, caseCode, day, inr } from '../format'

const STRIP = { 'On time': '#00897b', Upcoming: '#dde4e6' }

export default function BorrowerProfile() {
  const { code } = useParams()
  const meta = useMeta(), user = useUser(), toast = useToast(), navigate = useNavigate()
  const { data, error, reload } = useApi(`/borrowers/${code}`)
  const [showAll, setShowAll] = useState(false)
  if (error) return <Page title="Borrower"><ErrorBox message={error} retry={reload} /></Page>
  if (!data) return <Page title="Borrower"><Loading /></Page>
  const { borrower: b, cases, installments } = data
  const past = installments.filter((i) => i.status !== 'Upcoming')
  const open = cases.find((c) => c.status !== 'resolved')
  const rows = showAll ? installments : past.slice(-8).reverse()
  const createCase = async () => {
    try { const r = await api.post('/cases', { borrower_code: b.code }); toast('Case opened'); navigate(`/cases/${r.case.id}`) } catch (e) { toast(e.message, true) }
  }
  return (
    <Page title={b.name} intro={<span className="flex items-center"><Link className="link inline-flex items-center" to="/borrowers"><ChevronLeft size={15} />All borrowers</Link><span className="ml-3">{b.code}</span></span>}
      actions={open ? <Link className="btn btn-primary" to={`/cases/${open.id}`}>Open case {caseCode(open.id)}</Link>
        : b.dpd > 0 && user.role === 'manager' ? <button className="btn btn-primary" onClick={createCase}>Start a collections case</button> : null}>
      <KpiGrid className="mb-4 grid-cols-2 lg:grid-cols-5">
        <Kpi def={meta.kpis.outstanding} label="Outstanding" value={inr(b.outstanding)} sub={`of ${inr(b.principal)} borrowed`} />
        <Kpi def={meta.kpis.overdue} label="Overdue" value={inr(b.overdue)} sub={b.overdue ? 'Collect this amount' : 'Nothing to collect'} />
        <Kpi label="Days past due" value={b.dpd} sub={<Badge value={b.repayment_status} />} />
        <Kpi label="Monthly EMI" value={inr(b.emi)} sub={`${b.tenure_months} months at ${b.annual_rate}%`} />
        <Kpi label="Segment" value={<span className="text-xl">{b.segment}</span>} sub={`${b.late_last_6} of last 6 EMIs late`} />
      </KpiGrid>
      {meta.segments[b.segment] && <p className="mb-4 rounded-md bg-iris-soft px-4 py-2.5 text-ink"><b>Why {b.segment.toLowerCase()}?</b> {meta.segments[b.segment].rule}. Suggested action: {meta.segments[b.segment].action.toLowerCase()}.</p>}
      <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
        <Panel title="Repayment history" note={`${past.filter((i) => i.status === 'On time').length} of ${past.length} EMIs paid on time`}
          action={<button className="link" onClick={() => setShowAll(!showAll)}>{showAll ? 'Show recent' : `Show all ${installments.length} EMIs`}</button>}>
          <div className="mb-1.5 flex gap-1" role="img" aria-label="One block per EMI. Teal is on time, rust shades are late or unpaid, grey is upcoming.">
            {installments.map((i) => <span key={i.number} title={`EMI ${i.number}, due ${day(i.due_date)}: ${i.status}${i.days_late ? `, ${i.days_late} days` : ''}`} className="h-7 min-w-1 flex-1 rounded-sm"
              style={{ background: STRIP[i.status] ?? BUCKET_COLORS[bucketOf(i.days_late)] }} />)}
          </div>
          <p className="mb-3 text-[13px] text-muted">Each block is one EMI: teal was on time, rust was late (darker is later), grey is not due yet.</p>
          <div className="max-h-[430px] overflow-auto"><table className="table">
            <thead><tr><th>EMI</th><th>Due date</th><th className="num">Amount due</th><th className="num">Paid</th><th>Last payment</th><th>Mode</th><th>Status</th></tr></thead>
            <tbody>{rows.map((i) => (
              <tr key={i.number}><td>{i.number}</td><td>{day(i.due_date)}</td><td className="num">{inr(i.amount_due)}</td><td className="num">{i.paid ? inr(i.paid) : '–'}</td><td>{day(i.last_paid)}</td><td>{i.mode ?? '–'}</td>
                <td><Badge value={i.status} />{i.days_late > 0 && <span className="ml-2 text-[13px] text-muted">{i.days_late} days</span>}</td></tr>))}</tbody>
          </table></div>
        </Panel>
        <div className="space-y-4">
          <Panel title="Profile">
            <dl className="space-y-2.5">{[['Loan', b.loan_type], ['Disbursed', day(b.disbursed_on)], ['Phone', b.phone], ['Email', b.email], ['Location', `${b.city}, ${b.state}`.replace('Delhi, Delhi', 'Delhi')], ['Occupation', b.occupation], ['Monthly income', inr(b.monthly_income)], ['EMI to income', `${Math.round((100 * b.emi) / b.monthly_income)}%`]].map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4"><dt className="text-muted">{k}</dt><dd className="text-right font-medium break-all text-ink">{v}</dd></div>))}</dl>
          </Panel>
          <Panel title="Collections cases">
            {cases.length === 0 ? <p className="text-muted">No case has been needed so far.</p> : (
              <ul className="divide-y divide-line">{cases.map((c) => {
                const text = <><span className="font-semibold text-ink">{caseCode(c.id)}</span><span className="block text-[13px] text-muted">{day(c.opened_on)}, {c.agent ?? 'no agent'}</span></>
                const allowed = user.role === 'manager' || c.agent_id === user.agent_id
                return <li key={c.id} className="flex items-center justify-between py-2.5">{allowed ? <Link className="hover:underline" to={`/cases/${c.id}`}>{text}</Link> : <span>{text}</span>}<Badge value={c.status} /></li>
              })}</ul>)}
          </Panel>
        </div>
      </div>
    </Page>
  )
}
