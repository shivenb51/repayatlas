import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, session } from '../api'
import { Field } from '../components/ui'
import { BUCKET_COLORS } from '../format'

const DEMO = [['Collections manager', 'manager@repayatlas.demo'], ['Collection agent', 'ayesha@repayatlas.demo']]

export default function Login() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: DEMO[0][1], password: 'demo1234' })
  const [state, setState] = useState({ busy: false, error: null })
  const submit = async (event) => {
    event.preventDefault()
    setState({ busy: true, error: null })
    try {
      const result = await api.post('/auth/login', form)
      session.set(result)
      navigate(result.user.role === 'manager' ? '/dashboard' : '/cases')
    } catch (e) { setState({ busy: false, error: e.message }) }
  }
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_1fr]">
      <div className="hidden flex-col justify-between bg-pine p-12 text-white lg:flex">
        <span className="flex items-center gap-2.5 text-xl font-bold"><img src="/logo.svg" alt="" className="h-8 w-8 rounded-md ring-1 ring-white/20" />RepayAtlas</span>
        <div>
          <h1 className="max-w-lg text-[42px] leading-[1.1] font-bold tracking-[-0.02em] text-white">See every overdue loan, and what happens to it next</h1>
          <p className="mt-4 max-w-md text-base text-white/80">Track dues, assign cases, record promises and measure recovery in one place.</p>
        </div>
        <div>
          <div className="flex h-5 gap-0.5 overflow-hidden rounded" aria-hidden="true">
            {[['Current', 74], ['1-30', 10], ['31-60', 7], ['61-90', 4], ['90+', 5]].map(([b, w]) => <span key={b} style={{ width: `${w}%`, background: b === 'Current' ? '#5fd0c1' : b === '90+' ? '#f6d9c2' : BUCKET_COLORS[b] }} />)}
          </div>
          <p className="mt-3 text-[13px] text-white/70">Portfolio project with synthetic data. No real customers or payments.</p>
        </div>
      </div>
      <div className="flex items-center justify-center bg-white p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <h2 className="text-2xl font-bold tracking-tight">Sign in</h2>
          <Field label="Email"><input className="input h-11" type="email" autoComplete="username" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Password"><input className="input h-11" type="password" autoComplete="current-password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></Field>
          {state.error && <p role="alert" className="rounded-md bg-rust-soft px-3 py-2 text-[#7a340d]">{state.error}</p>}
          <button className="btn btn-primary h-11 w-full" disabled={state.busy}>{state.busy ? 'Signing in' : 'Sign in'}</button>
          <div className="border-t border-line pt-4">
            <p className="mb-2 text-muted">Demo accounts, password demo1234</p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO.map(([label, email]) => <button key={email} type="button" className={`btn btn-plain px-2 text-[13px] ${form.email === email ? 'border-teal-dark! text-teal-dark!' : ''}`}
                onClick={() => setForm({ email, password: 'demo1234' })}>{label}</button>)}
            </div>
          </div>
        </form>
      </div>
    </div>
  )
}
