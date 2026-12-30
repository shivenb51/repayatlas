import { AlertTriangle, Check, ChevronLeft } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, useApi } from '../api'
import { useMeta, useUser } from '../components/Layout'
import { Badge, ErrorBox, Field, FormDialog, Kpi, KpiGrid, Loading, Page, Panel, useToast } from '../components/ui'
import { caseCode, day, dayTime, inr, shiftDays } from '../format'

const STEPS = [['new', 'Overdue'], ['assigned', 'Assigned'], ['contacted', 'Contacted'], ['promised', 'Promised'], ['resolved', 'Resolved']]
const OUTCOMES = { no_answer: 'No answer', spoke: 'Spoke, no commitment', refused: 'Refused or disputed', promise_to_pay: 'Promised to pay' }

function Stepper({ status, reached }) {
  const at = STEPS.findIndex(([key]) => key === (status === 'escalated' ? (reached ? 'contacted' : 'assigned') : status))
  return (
    <ol className="flex items-start">
      {STEPS.map(([key, label], i) => {
        const done = i < at || status === 'resolved', now = i === at && !done
        return (
          <li key={key} aria-current={now ? 'step' : undefined} className="relative flex-1 text-center">
            {i > 0 && <span className={`absolute top-3.5 right-1/2 h-0.5 w-full ${i <= at ? 'bg-teal' : 'bg-line'}`} />}
            <span className={`relative z-10 mx-auto grid h-7 w-7 place-items-center rounded-full border-2 ${done ? 'border-teal bg-teal text-white' : now ? 'border-teal bg-white' : 'border-line bg-white'}`}>
              {done ? <Check size={15} strokeWidth={3} /> : now && <span className="h-2.5 w-2.5 rounded-full bg-teal" />}</span>
            <span className={`mt-1.5 block text-[13px] ${now || done ? 'font-semibold text-ink' : 'text-muted'}`}>{label}</span>
          </li>
        )
      })}
    </ol>
  )
}

function AssignForm({ c, act, close }) {
  const { agents } = useMeta()
  const [agent, setAgent] = useState('')
  const options = agents.filter((a) => a.id !== c.agent_id).sort((a, b) => a.open_cases / a.capacity - b.open_cases / b.capacity)
  return (
    <FormDialog title={c.agent ? 'Reassign case' : 'Assign case'} submit={c.agent ? 'Reassign case' : 'Assign case'} onClose={close}
      onSubmit={() => { if (!agent) throw new Error('Choose an agent'); return act(`/cases/${c.id}/assign`, { agent_id: Number(agent) }, 'Case assigned') }}>
      <Field label="Agent" hint="Sorted by free capacity. The number shows open cases against capacity.">
        <select className="input" value={agent} onChange={(e) => setAgent(e.target.value)}><option value="">Choose an agent</option>
          {options.map((a) => <option key={a.id} value={a.id}>{a.name}, {a.region} ({a.open_cases} of {a.capacity})</option>)}</select></Field>
    </FormDialog>
  )
}

function FollowUpForm({ c, act, close }) {
  const { as_of } = useMeta()
  const [f, setF] = useState({ channel: 'Call', date: as_of, time: '11:00', notes: '' })
  const set = (key) => (e) => setF({ ...f, [key]: e.target.value })
  const digital = f.channel === 'WhatsApp' || f.channel === 'SMS'
  return (
    <FormDialog title="Schedule follow-up" submit="Schedule follow-up" onClose={close}
      onSubmit={() => act(`/cases/${c.id}/follow-ups`, { channel: f.channel, scheduled_at: `${f.date}T${f.time}:00`, notes: f.notes }, 'Follow-up scheduled')}>
      <Field label="Channel"><select className="input" value={f.channel} onChange={set('channel')}>{['Call', 'WhatsApp', 'SMS', 'Field visit'].map((x) => <option key={x}>{x}</option>)}</select></Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Date"><input type="date" className="input" min={as_of} value={f.date} onChange={set('date')} /></Field>
        <Field label="Time" hint="08:00 to 19:00 only"><input type="time" className="input" min="08:00" max="19:00" value={f.time} onChange={set('time')} /></Field>
      </div>
      {digital && <div className="rounded-md bg-teal-soft p-3 text-ink"><p className="mb-1 text-[13px] font-semibold">Message preview (simulated, nothing is sent)</p>
        Hello {c.name.split(' ')[0]}, {inr(c.overdue)} is overdue on your {c.loan_type.toLowerCase()}. Please pay or reply with a date that works for you. If you have already paid, ignore this message.</div>}
      <Field label="Notes (optional)"><textarea className="input" maxLength={300} value={f.notes} onChange={set('notes')} /></Field>
    </FormDialog>
  )
}

function ResultForm({ task, act, close }) {
  const [f, setF] = useState({ outcome: 'spoke', notes: '' })
  return (
    <FormDialog title={`Log result: ${task.channel}`} submit="Save result" onClose={close} onSubmit={() => act(`/follow-ups/${task.id}/complete`, f, 'Result saved')}>
      <Field label="What happened?" hint="If the borrower agreed to pay, close this and use Record promise instead.">
        <select className="input" value={f.outcome} onChange={(e) => setF({ ...f, outcome: e.target.value })}>{['spoke', 'no_answer', 'refused'].map((k) => <option key={k} value={k}>{OUTCOMES[k]}</option>)}</select></Field>
      <Field label="Notes (optional)"><textarea className="input" maxLength={300} value={f.notes} onChange={(e) => setF({ ...f, notes: e.target.value })} /></Field>
    </FormDialog>
  )
}

function PromiseForm({ c, act, close }) {
  const { as_of } = useMeta()
  const [f, setF] = useState({ amount: c.overdue, due_on: shiftDays(as_of, 5) })
  return (
    <FormDialog title="Record promise to pay" submit="Record promise" onClose={close} onSubmit={() => act(`/cases/${c.id}/commitments`, { amount: Number(f.amount), due_on: f.due_on }, 'Promise recorded')}>
      <Field label="Promised amount (₹)" hint={`${inr(c.overdue)} is overdue`}><input type="number" className="input" min="1" max={c.overdue} value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value })} /></Field>
      <Field label="Promised date"><input type="date" className="input" min={as_of} value={f.due_on} onChange={(e) => setF({ ...f, due_on: e.target.value })} /></Field>
    </FormDialog>
  )
}

function PaymentForm({ c, act, close }) {
  const [f, setF] = useState({ amount: c.overdue, mode: 'UPI' })
  return (
    <FormDialog title="Record simulated payment" submit="Record payment" onClose={close}
      onSubmit={() => act(`/cases/${c.id}/payments`, { amount: Number(f.amount), mode: f.mode }, (r) => (r.receipt.resolved ? `Case resolved. Receipt ${r.receipt.receipt_no}` : `Payment recorded. Receipt ${r.receipt.receipt_no}`))}>
      <Field label="Amount (₹)" hint={`${inr(c.overdue)} is overdue. The oldest EMI is cleared first.`}><input type="number" className="input" min="1" max={c.overdue} value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value })} /></Field>
      <Field label="Payment mode"><select className="input" value={f.mode} onChange={(e) => setF({ ...f, mode: e.target.value })}>{['UPI', 'Net banking', 'Debit card', 'Cash at branch', 'Auto-debit'].map((x) => <option key={x}>{x}</option>)}</select></Field>
    </FormDialog>
  )
}

function StatusForm({ c, act, close }) {
  const up = c.status !== 'escalated'
  const [reason, setReason] = useState('')
  return (
    <FormDialog title={up ? 'Escalate case' : 'Return to normal follow-up'} submit={up ? 'Escalate case' : 'Return case'} onClose={close}
      onSubmit={() => act(`/cases/${c.id}/status`, { status: up ? 'escalated' : 'contacted', reason }, up ? 'Case escalated' : 'Case returned to follow-up')}>
      <Field label="Reason" hint="Saved in the case history"><textarea className="input" maxLength={200} value={reason} onChange={(e) => setReason(e.target.value)} /></Field>
    </FormDialog>
  )
}

/** One sentence that tells the user what to do now, plus the button that does it. */
function nextStep(c, task, promise, manager, asOf) {
  if (c.status === 'resolved') return { text: `All overdue EMIs were cleared on ${day(c.resolved_on)}. No action is needed.` }
  if (!c.agent) return manager ? { text: 'Nobody owns this case yet. Assign it to an agent with free capacity.', label: 'Assign case', form: 'assign' } : { text: 'Waiting for a manager to assign this case.' }
  if (promise) return { text: `The borrower promised ${inr(promise.amount)} by ${day(promise.due_on)}. Record the payment when it arrives.`, label: 'Record payment', form: 'payment' }
  if (task) return { text: `${task.channel} ${task.scheduled_at.slice(0, 10) < asOf ? 'was due on' : 'is planned for'} ${dayTime(task.scheduled_at)}. Log what happened, or record a promise if the borrower agreed to pay.`, label: 'Log result', form: 'result' }
  return { text: 'No follow-up is planned. Schedule the next contact so the case keeps moving.', label: 'Schedule follow-up', form: 'followup' }
}

export default function CaseDetail() {
  const { id } = useParams()
  const user = useUser(), toast = useToast(), meta = useMeta()
  const { data, error, reload, setData } = useApi(`/cases/${id}`)
  const [form, setForm] = useState(null)
  if (error) return <Page title="Case"><ErrorBox message={error} retry={reload} /></Page>
  if (!data) return <Page title="Case"><Loading /></Page>

  const { case: c, follow_ups: tasks, commitments, events, recovered } = data
  const manager = user.role === 'manager', open = c.status !== 'resolved'
  const task = tasks.find((t) => t.status === 'pending'), promise = commitments.find((p) => p.status === 'open')
  const next = nextStep(c, task, promise, manager, meta.as_of)
  const act = async (path, body, message) => {
    const result = await api.post(path, body)
    setData(result)
    setForm(null)
    meta.refresh() // agent workloads may have changed
    toast(typeof message === 'function' ? message(result) : message)
  }
  const buttons = open && [
    c.agent && !task && ['followup', 'Schedule follow-up'], c.agent && task && ['result', 'Log result'], c.agent && !promise && ['promise', 'Record promise'],
    c.agent && ['payment', 'Record payment'], manager && ['assign', c.agent ? 'Reassign' : 'Assign case'],
    c.agent && ['status', c.status === 'escalated' ? 'Return to follow-up' : 'Escalate'],
  ].filter((x) => x && x[0] !== next.form)
  const Form = { assign: AssignForm, followup: FollowUpForm, result: ResultForm, promise: PromiseForm, payment: PaymentForm, status: StatusForm }[form]

  return (
    <Page title={`${caseCode(c.id)}: ${c.name}`} intro={<span className="flex items-center"><Link className="link inline-flex items-center" to="/cases"><ChevronLeft size={15} />All cases</Link><Link className="link ml-4" to={`/borrowers/${c.code}`}>View borrower {c.code}</Link></span>}
      actions={<><Badge value={c.status} />{open && <Badge value={c.priority} />}</>}>
      <Panel className="mb-4">
        <Stepper status={c.status} reached={tasks.some((t) => t.outcome && t.outcome !== 'no_answer')} />
        {c.status === 'escalated' && <p className="mt-4 flex items-center gap-2 font-medium text-age-4"><AlertTriangle size={16} />This case is escalated and needs senior attention.</p>}
        <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-line pt-4">
          <p className="min-w-64 flex-1 text-[15px] text-ink"><b>Next step:</b> {next.text}</p>
          {next.form && <button className="btn btn-primary" onClick={() => setForm(next.form)}>{next.label}</button>}
        </div>
        {buttons && buttons.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{buttons.map(([key, label]) => <button key={key} className={`btn ${label === 'Escalate' ? 'btn-warn' : 'btn-plain'}`} onClick={() => setForm(key)}>{label}</button>)}</div>}
      </Panel>
      <KpiGrid className="mb-4 grid-cols-2 lg:grid-cols-5">
        <Kpi label="Overdue now" value={inr(open ? c.overdue : 0)} sub={`${inr(c.opened_overdue)} when opened`} />
        <Kpi label="Recovered on this case" value={inr(recovered)} sub="Payments after the due date" />
        <Kpi label="Days past due" value={open ? c.dpd : 0} sub={`${c.opened_dpd} when opened`} />
        <Kpi label="Agent" value={<span className="text-xl">{c.agent ?? 'Unassigned'}</span>} sub={c.assigned_on ? `Since ${day(c.assigned_on)}` : `Waiting since ${day(c.opened_on)}`} />
        <Kpi label="Borrower" value={<span className="text-xl">{c.segment}</span>} sub={c.phone} />
      </KpiGrid>
      <div className="grid gap-4 xl:grid-cols-[1.35fr_1fr]">
        <div className="space-y-4">
          <Panel title="Follow-ups" note={`${tasks.filter((t) => t.status === 'completed').length} completed, ${tasks.filter((t) => t.status === 'missed').length} missed`}>
            {tasks.length === 0 ? <p className="text-muted">No follow-up has been scheduled yet.</p> : (
              <div className="max-h-[360px] overflow-auto"><table className="table"><thead><tr><th>Scheduled</th><th>Channel</th><th>Agent</th><th>Status</th><th>Result</th></tr></thead>
                <tbody>{tasks.map((t) => <tr key={t.id}><td>{dayTime(t.scheduled_at)}</td><td>{t.channel}</td><td>{t.agent}</td><td><Badge value={t.status} /></td><td className="whitespace-normal!">{t.outcome ? OUTCOMES[t.outcome] : t.notes || '–'}</td></tr>)}</tbody></table></div>)}
          </Panel>
          <Panel title="Promises to pay">
            {commitments.length === 0 ? <p className="text-muted">The borrower has not made a promise yet.</p> : (
              <div className="overflow-x-auto"><table className="table"><thead><tr><th>Made on</th><th className="num">Amount</th><th>Pay by</th><th>Status</th></tr></thead>
                <tbody>{commitments.map((p) => <tr key={p.id}><td>{day(p.promised_on)}</td><td className="num font-semibold text-ink">{inr(p.amount)}</td><td>{day(p.due_on)}</td><td><Badge value={p.status} /></td></tr>)}</tbody></table></div>)}
          </Panel>
        </div>
        <Panel title="Case history">
          <ol className="max-h-[680px] space-y-4 overflow-auto pr-1">{events.map((e) => (
            <li key={e.id} className="relative pl-5"><span className={`absolute top-1.5 left-0 h-2 w-2 rounded-full ${['payment', 'resolved'].includes(e.kind) ? 'bg-teal' : ['promise_broken', 'missed', 'escalated'].includes(e.kind) ? 'bg-age-2' : 'bg-[#a9b6bc]'}`} />
              <p className="font-medium text-ink">{e.detail}</p><p className="text-[13px] text-muted">{day(e.event_on)}, {e.actor}</p></li>))}</ol>
        </Panel>
      </div>
      {Form && <Form c={c} task={task} act={act} close={() => setForm(null)} />}
    </Page>
  )
}
