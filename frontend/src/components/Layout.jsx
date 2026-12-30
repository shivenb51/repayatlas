import { BarChart3, FolderKanban, LayoutDashboard, LogOut, Users, UsersRound } from 'lucide-react'
import { createContext, useContext } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { session, useApi } from '../api'
import { day } from '../format'
import { ErrorBox, Loading } from './ui'

const MetaContext = createContext(null)
/** Business date, filter options, KPI definitions and the agent list. */
export const useMeta = () => useContext(MetaContext)
export const useUser = () => session.get()?.user

const LINKS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, manager: true },
  { to: '/borrowers', label: 'Borrowers', icon: Users },
  { to: '/cases', label: 'Cases', icon: FolderKanban },
  { to: '/agents', label: 'Agents', icon: UsersRound, manager: true },
  { to: '/analytics', label: 'Analytics', icon: BarChart3, manager: true },
]

export default function Layout() {
  const user = useUser()
  const navigate = useNavigate()
  const { data: meta, error, reload } = useApi('/meta')
  const signOut = () => { session.clear(); navigate('/login') }
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[224px_1fr]">
      <aside className="bg-pine text-white"><div className="flex flex-col lg:sticky lg:top-0 lg:h-screen">
        <div className="flex items-center justify-between px-5 py-4 lg:py-6">
          <span className="flex items-center gap-2.5 text-lg font-bold tracking-tight"><img src="/logo.svg" alt="" className="h-7 w-7 rounded-md ring-1 ring-white/20" />RepayAtlas</span>
          <button onClick={signOut} aria-label="Sign out" className="p-1 text-white/80 hover:text-white lg:hidden"><LogOut size={18} /></button>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:pb-0">
          {LINKS.filter((l) => !l.manager || user.role === 'manager').map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) =>
              `flex h-10 shrink-0 items-center gap-3 rounded-md px-3 font-medium ${isActive ? 'bg-white text-pine' : 'text-white/85 hover:bg-white/10'}`}>
              <Icon size={18} />{label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto hidden border-t border-white/15 p-5 lg:block">
          <p className="font-semibold">{user.name}</p>
          <p className="text-[13px] text-white/75">{user.role === 'manager' ? 'Collections manager' : 'Collection agent'}</p>
          <button onClick={signOut} className="mt-3 flex items-center gap-2 text-white/85 hover:text-white"><LogOut size={16} />Sign out</button>
        </div>
      </div></aside>
      <main className="min-w-0">
        <div className="border-b border-line bg-white px-4 py-2 text-[13px] text-muted sm:px-7">
          Synthetic data. Nothing here is a real customer, message or payment.{meta && <> Business date: <b className="font-semibold text-ink">{day(meta.as_of)}</b></>}
        </div>
        {error ? <div className="p-7"><ErrorBox message={error} retry={reload} /></div>
          : meta ? <MetaContext.Provider value={{ ...meta, refresh: reload }}><Outlet /></MetaContext.Provider>
          : <div className="p-7"><Loading /></div>}
      </main>
    </div>
  )
}
