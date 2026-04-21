import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchFraudFlags } from '../api/dashboard'
import { ShieldAlert, AlertTriangle, Zap, User, RefreshCw, ChevronLeft, ChevronRight } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

const FRAUD_CONFIG = {
    cycle_attempt: { label: 'Cycle Attempt', color: 'bg-red-900/40 text-red-300 border-red-700/50', icon: AlertTriangle },
    self_referral: { label: 'Self Referral', color: 'bg-orange-900/40 text-orange-300 border-orange-700/50', icon: User },
    velocity_breach: { label: 'Velocity Breach', color: 'bg-yellow-900/40 text-yellow-300 border-yellow-700/50', icon: Zap },
    duplicate_attempt: { label: 'Duplicate', color: 'bg-blue-900/40 text-blue-300 border-blue-700/50', icon: ShieldAlert },
}

const FILTER_OPTS = [
    { value: '', label: 'All Types' },
    { value: 'cycle_attempt', label: 'Cycle Attempts' },
    { value: 'self_referral', label: 'Self Referrals' },
    { value: 'velocity_breach', label: 'Velocity Breaches' },
    { value: 'duplicate_attempt', label: 'Duplicates' },
]

const PAGE_SIZE = 20

export default function FraudMonitor() {
    const [filter, setFilter] = useState('')
    const [page, setPage] = useState(0)

    const { data: flags = [], isLoading, refetch } = useQuery({
        queryKey: ['fraud-flags', filter, page],
        queryFn: () => fetchFraudFlags({
            flag_type: filter || undefined,
            skip: page * PAGE_SIZE,
            limit: PAGE_SIZE,
        }),
        refetchInterval: 15_000,
    })

    return (
        <div className="p-6 space-y-5 fade-in">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Fraud Monitor</h1>
                    <p className="text-slate-400 text-sm mt-1">All detected fraud events and violations</p>
                </div>
                <button
                    onClick={() => refetch()}
                    className="flex items-center gap-2 text-slate-400 hover:text-white text-sm transition-colors"
                >
                    <RefreshCw size={14} /> Refresh
                </button>
            </div>

            {/* Filter tabs */}
            <div className="flex gap-2 flex-wrap">
                {FILTER_OPTS.map(({ value, label }) => (
                    <button
                        key={value}
                        onClick={() => { setFilter(value); setPage(0) }}
                        className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-all ${filter === value
                                ? 'bg-blue-600 text-white border-blue-500 shadow-lg shadow-blue-500/20'
                                : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-white hover:border-slate-700'
                            }`}
                    >
                        {label}
                    </button>
                ))}
            </div>

            {/* Content */}
            {isLoading ? (
                <div className="space-y-2">
                    {Array(6).fill(0).map((_, i) => <div key={i} className="h-20 skeleton" />)}
                </div>
            ) : flags.length === 0 ? (
                <div className="bg-slate-900 border border-slate-800 rounded-2xl p-16 text-center">
                    <ShieldAlert size={44} className="text-green-400 mx-auto mb-4" />
                    <p className="text-white font-semibold text-lg">No fraud detected</p>
                    <p className="text-slate-400 text-sm mt-1">The system is clean for this filter</p>
                </div>
            ) : (
                <div className="space-y-2">
                    {flags.map((flag) => {
                        const cfg = FRAUD_CONFIG[flag.flag_type] || FRAUD_CONFIG.cycle_attempt
                        const Icon = cfg.icon
                        let timeAgo = '—'
                        try { timeAgo = formatDistanceToNow(new Date(flag.created_at), { addSuffix: true }) }
                        catch { }

                        return (
                            <div
                                key={flag.flag_id}
                                className="bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-2xl p-4 flex items-start gap-4 transition-all slide-in"
                            >
                                <div className={`p-2.5 rounded-xl border shrink-0 ${cfg.color}`}>
                                    <Icon size={16} />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                        <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${cfg.color}`}>
                                            {cfg.label}
                                        </span>
                                        {flag.resolved && (
                                            <span className="text-xs text-green-400 bg-green-900/30 border border-green-800/40 px-2 py-0.5 rounded-full">
                                                ✓ Resolved
                                            </span>
                                        )}
                                    </div>
                                    <p className="text-sm text-slate-300 mt-1.5 font-mono truncate">
                                        User: <span className="text-blue-400">{flag.user_id}</span>
                                    </p>
                                    {flag.referrer_id && (
                                        <p className="text-xs text-slate-500 font-mono truncate mt-0.5">
                                            Referrer: {flag.referrer_id}
                                        </p>
                                    )}
                                    {flag.details?.cycle_path && (
                                        <p className="text-xs text-red-400 mt-1 font-mono">
                                            Path: {
                                                Array.isArray(flag.details.cycle_path)
                                                    ? flag.details.cycle_path.join(' → ')
                                                    : flag.details.cycle_path
                                            }
                                        </p>
                                    )}
                                </div>
                                <span className="text-xs text-slate-600 whitespace-nowrap shrink-0 mt-1">{timeAgo}</span>
                            </div>
                        )
                    })}
                </div>
            )}

            {/* Pagination */}
            <div className="flex items-center gap-3 justify-center">
                <button
                    disabled={page === 0}
                    onClick={() => setPage(p => p - 1)}
                    className="flex items-center gap-1 px-3 py-1.5 text-xs bg-slate-900 border border-slate-800 rounded-xl disabled:opacity-40 hover:bg-slate-800 transition-colors text-slate-400"
                >
                    <ChevronLeft size={14} /> Previous
                </button>
                <span className="text-xs text-slate-500 tabular-nums">Page {page + 1}</span>
                <button
                    disabled={flags.length < PAGE_SIZE}
                    onClick={() => setPage(p => p + 1)}
                    className="flex items-center gap-1 px-3 py-1.5 text-xs bg-slate-900 border border-slate-800 rounded-xl disabled:opacity-40 hover:bg-slate-800 transition-colors text-slate-400"
                >
                    Next <ChevronRight size={14} />
                </button>
            </div>
        </div>
    )
}
