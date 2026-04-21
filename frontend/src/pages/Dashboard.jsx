import { useQuery } from '@tanstack/react-query'
import { fetchMetrics, fetchTopReferrers } from '../api/dashboard'
import MetricCard from '../components/metrics/MetricCard'
import { buildReferralBreakdown, calculateHealthPct } from '../lib/dashboard'
import {
    Users, GitBranch, CheckCircle, XCircle,
    ShieldAlert, DollarSign, AlertTriangle, Zap, TrendingUp
} from 'lucide-react'
import {
    BarChart, Bar, XAxis, YAxis, Tooltip,
    ResponsiveContainer, PieChart, Pie, Cell, Legend
} from 'recharts'

const PIE_COLORS = ['#22c55e', '#ef4444', '#f59e0b', '#8b5cf6']

const CustomTooltipStyle = {
    contentStyle: {
        background: '#0f172a',
        border: '1px solid #1e293b',
        borderRadius: 12,
        padding: '10px 14px',
        fontSize: 12,
        color: '#e2e8f0',
    },
    cursor: { fill: 'rgba(255,255,255,0.04)' },
}

export default function Dashboard() {
    const { data: metrics, isLoading } = useQuery({
        queryKey: ['metrics'],
        queryFn: fetchMetrics,
        refetchInterval: 10_000,
    })
    const { data: topRefs = [] } = useQuery({
        queryKey: ['top-referrers'],
        queryFn: fetchTopReferrers,
        refetchInterval: 30_000,
    })

    if (isLoading) return <LoadingScreen />

    const m = metrics || {}
    const pieData = buildReferralBreakdown(m)
    const healthPct = calculateHealthPct(m)

    return (
        <div className="page-shell fade-in">
            <div className="flex items-center justify-between gap-4 flex-wrap">
                <div>
                    <span className="eyebrow">Operations Overview</span>
                    <h1 className="page-title">Referral Control Center</h1>
                    <p className="page-subtitle">Live metrics, fraud pressure, and payout health across the full referral graph.</p>
                </div>
                <div className="glass-panel flex items-center gap-2 px-3 py-2 text-xs text-slate-300">
                    <TrendingUp size={14} className="text-blue-400" />
                    Auto-refresh 10s
                </div>
            </div>

            <div className="hero-band">
                <div>
                    <p className="hero-kicker">Engine health</p>
                    <p className="hero-value">{healthPct}% active</p>
                    <p className="hero-copy">
                        {m.valid_referrals || 0} accepted referrals and ₹{Number(m.total_rewards_distributed || 0).toFixed(2)} distributed.
                    </p>
                </div>
                <div className="hero-meta">
                    <div>
                        <span className="hero-label">Fraud load</span>
                        <strong>{m.fraud_attempts || 0}</strong>
                    </div>
                    <div>
                        <span className="hero-label">Top referrers</span>
                        <strong>{topRefs.length}</strong>
                    </div>
                    <div>
                        <span className="hero-label">Rejected</span>
                        <strong>{m.rejected_referrals || 0}</strong>
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                <MetricCard label="Total Users" value={m.total_users} icon={Users} color="blue" />
                <MetricCard label="Total Referrals" value={m.total_referrals} icon={GitBranch} color="indigo" />
                <MetricCard label="Valid Referrals" value={m.valid_referrals} icon={CheckCircle} color="green" />
                <MetricCard label="Rejected" value={m.rejected_referrals} icon={XCircle} color="red" />
                <MetricCard label="Fraud Attempts" value={m.fraud_attempts} icon={ShieldAlert} color="red" />
                <MetricCard
                    label="Rewards Distributed"
                    value={`₹${Number(m.total_rewards_distributed || 0).toFixed(2)}`}
                    icon={DollarSign}
                    color="yellow"
                />
                <MetricCard
                    label="Cycle Attempts"
                    value={m.cycle_attempts}
                    icon={AlertTriangle}
                    color="red"
                    sub="DAG violations blocked"
                />
                <MetricCard
                    label="Velocity Breaches"
                    value={m.velocity_breaches}
                    icon={Zap}
                    color="yellow"
                    sub="Rate limit violations"
                />
            </div>

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                <div className="glass-panel p-5">
                    <h2 className="text-white font-semibold mb-4">Referral Breakdown</h2>
                    <ResponsiveContainer width="100%" height={240}>
                        <PieChart>
                            <Pie
                                data={pieData}
                                dataKey="value"
                                nameKey="name"
                                cx="50%"
                                cy="50%"
                                outerRadius={85}
                                innerRadius={45}
                                paddingAngle={3}
                                label={({ name, value }) => value > 0 ? `${name}: ${value}` : ''}
                                labelLine={false}
                            >
                                {pieData.map((_, i) => (
                                    <Cell key={i} fill={PIE_COLORS[i]} stroke="transparent" />
                                ))}
                            </Pie>
                            <Tooltip {...CustomTooltipStyle} />
                            <Legend
                                iconType="circle"
                                iconSize={8}
                                wrapperStyle={{ fontSize: 12, color: '#94a3b8' }}
                            />
                        </PieChart>
                    </ResponsiveContainer>
                </div>

                <div className="glass-panel p-5">
                    <h2 className="text-white font-semibold mb-4">Top Referrers</h2>
                    <ResponsiveContainer width="100%" height={240}>
                        <BarChart data={topRefs.slice(0, 8)} barSize={24}>
                            <XAxis
                                dataKey="name"
                                tick={{ fill: '#64748b', fontSize: 11 }}
                                tickFormatter={(value) => value.split(' ')[0]}
                                axisLine={false}
                                tickLine={false}
                            />
                            <YAxis
                                tick={{ fill: '#64748b', fontSize: 11 }}
                                axisLine={false}
                                tickLine={false}
                            />
                            <Tooltip {...CustomTooltipStyle} />
                            <Bar
                                dataKey="referral_count"
                                name="Referrals"
                                fill="#38bdf8"
                                radius={[8, 8, 0, 0]}
                            />
                        </BarChart>
                    </ResponsiveContainer>
                </div>
            </div>

            <div className="glass-panel p-5">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-white font-semibold">User Health</h2>
                    <span className="text-slate-400 text-sm">{healthPct}% active</span>
                </div>
                <div className="flex gap-8 flex-wrap">
                    <Stat label="Active" value={m.active_users} color="text-green-400" />
                    <Stat label="Flagged" value={m.flagged_users} color="text-red-400" />
                    <Stat label="Total" value={m.total_users} color="text-blue-400" />
                </div>
                <div className="mt-4 bg-slate-800/90 rounded-full h-2.5 overflow-hidden">
                    <div
                        className="bg-gradient-to-r from-green-500 to-cyan-400 h-2.5 rounded-full transition-all duration-700"
                        style={{ width: `${healthPct}%` }}
                    />
                </div>
            </div>
        </div>
    )
}

function Stat({ label, value, color }) {
    return (
        <div>
            <p className={`text-2xl font-bold tabular-nums ${color}`}>{value ?? 0}</p>
            <p className="text-xs text-slate-400 mt-0.5 uppercase tracking-wider">{label}</p>
        </div>
    )
}

function LoadingScreen() {
    return (
        <div className="page-shell space-y-6">
            <div className="h-8 w-48 skeleton" />
            <div className="h-40 skeleton" />
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                {Array(8).fill(0).map((_, i) => (
                    <div key={i} className="h-28 skeleton" />
                ))}
            </div>
            <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                <div className="h-72 skeleton" />
                <div className="h-72 skeleton" />
            </div>
        </div>
    )
}
