import { NavLink } from 'react-router-dom'
import {
    LayoutDashboard,
    GitBranch,
    ShieldAlert,
    Activity,
    Zap,
    Menu,
    X,
    LogOut,
} from 'lucide-react'
import { useAppStore } from '../../store/useAppStore'
import { logoutUser } from '../../api/dashboard'

const LINKS = [
    { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/graph', icon: GitBranch, label: 'Graph Explorer' },
    { to: '/fraud', icon: ShieldAlert, label: 'Fraud Monitor' },
    { to: '/feed', icon: Activity, label: 'Live Feed' },
    { to: '/simulate', icon: Zap, label: 'Simulator' },
]

export default function Sidebar({ open, onToggle }) {
    const { wsConnected, activities, authUser, clearAuth } = useAppStore()

    const handleLogout = async () => {
        try {
            await logoutUser()
        } catch {
            // Best-effort logout; clear client auth regardless.
        } finally {
            clearAuth()
        }
    }

    return (
        <>
            <button
                type="button"
                onClick={onToggle}
                className="fixed right-4 top-4 z-40 flex h-11 w-11 items-center justify-center rounded-2xl border border-white/10 bg-slate-950/80 text-slate-100 shadow-xl backdrop-blur lg:hidden"
            >
                {open ? <X size={18} /> : <Menu size={18} />}
            </button>
            <div
                className={`fixed inset-0 z-20 bg-slate-950/55 backdrop-blur-sm transition-opacity lg:hidden ${open ? 'opacity-100' : 'pointer-events-none opacity-0'}`}
                onClick={onToggle}
            />
            <aside className={`fixed left-0 top-0 z-30 flex h-screen w-72 shrink-0 flex-col border-r border-white/10 bg-slate-950/88 backdrop-blur-xl transition-transform duration-300 lg:sticky lg:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
                <div className="border-b border-white/10 p-5">
                    <div className="flex items-center gap-2.5">
                        <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-400 via-sky-500 to-indigo-600 shadow-lg shadow-sky-500/25">
                            <GitBranch size={16} className="text-white" />
                        </div>
                        <div>
                            <p className="font-bold text-white text-sm tracking-[0.24em]">REFERRAL</p>
                            <p className="font-bold text-cyan-300 text-sm tracking-[0.32em] -mt-0.5">ENGINE</p>
                        </div>
                    </div>

                    <div className={`mt-4 flex w-fit items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium ${wsConnected
                            ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                            : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
                        }`}>
                        <span className={`w-1.5 h-1.5 rounded-full ${wsConnected ? 'bg-green-400 live-dot' : 'bg-red-400'}`} />
                        {wsConnected ? 'Live' : 'Reconnecting...'}
                    </div>
                    {authUser && (
                        <div className="mt-4 rounded-2xl border border-white/10 bg-white/5 p-3">
                            <p className="text-sm font-semibold text-white">{authUser.name}</p>
                            <p className="text-xs text-slate-400">{authUser.email}</p>
                            <button onClick={handleLogout} className="secondary-button mt-3 w-full justify-center">
                                <LogOut size={14} /> Logout
                            </button>
                        </div>
                    )}
                </div>

                <nav className="flex-1 space-y-1 p-3">
                    {LINKS.map(({ to, icon: Icon, label }) => (
                        <NavLink
                            key={to}
                            to={to}
                            end={to === '/'}
                            onClick={() => open && onToggle()}
                            className={({ isActive }) =>
                                `flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-medium transition-all duration-150 ${isActive
                                    ? 'bg-gradient-to-r from-sky-500/80 to-indigo-500/80 text-white shadow-lg shadow-sky-500/20'
                                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                                }`
                            }
                        >
                            {({ isActive }) => (
                                <>
                                    <Icon size={16} className={isActive ? 'text-white' : 'text-slate-500'} />
                                    {label}
                                    {label === 'Live Feed' && activities.length > 0 && (
                                        <span className="ml-auto min-w-[18px] rounded-full bg-sky-500 px-1.5 py-0.5 text-center text-[10px] font-bold text-white">
                                            {activities.length > 99 ? '99+' : activities.length}
                                        </span>
                                    )}
                                </>
                            )}
                        </NavLink>
                    ))}
                </nav>

                <div className="border-t border-white/10 p-4">
                    <p className="font-mono text-[11px] text-slate-500">v1.0.0 · DAG Engine</p>
                    <p className="mt-2 text-xs leading-relaxed text-slate-400">Cycle-safe referrals, live fraud telemetry, and reward propagation from one surface.</p>
                </div>
            </aside>
        </>
    )
}
