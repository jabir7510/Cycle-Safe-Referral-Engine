import { useAppStore } from '../store/useAppStore'
import { CheckCircle, AlertTriangle, ShieldAlert, DollarSign, Wifi, WifiOff, Trash2 } from 'lucide-react'

const EVENT_CONFIG = {
    REFERRAL_VALID: { icon: CheckCircle, color: 'text-green-400', bg: 'bg-green-400/10  border-green-500/20', label: 'Referral Valid' },
    CYCLE_DETECTED: { icon: AlertTriangle, color: 'text-red-400', bg: 'bg-red-400/10    border-red-500/20', label: 'Cycle Blocked' },
    FRAUD_FLAGGED: { icon: ShieldAlert, color: 'text-yellow-400', bg: 'bg-yellow-400/10 border-yellow-500/20', label: 'Fraud Flagged' },
    REWARD_DISTRIBUTED: { icon: DollarSign, color: 'text-purple-400', bg: 'bg-purple-400/10 border-purple-500/20', label: 'Reward Sent' },
}

export default function ActivityFeed() {
    const { activities, wsConnected, clearActivities } = useAppStore()

    return (
        <div className="p-6 space-y-5 fade-in">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Live Activity Feed</h1>
                    <p className="text-slate-400 text-sm mt-1">Real-time events from the referral engine</p>
                </div>
                <div className="flex items-center gap-3">
                    {activities.length > 0 && (
                        <button
                            onClick={clearActivities}
                            className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-white transition-colors"
                        >
                            <Trash2 size={12} /> Clear
                        </button>
                    )}
                    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border ${wsConnected
                            ? 'bg-green-900/30 text-green-400 border-green-800/50'
                            : 'bg-red-900/30 text-red-400 border-red-800/50'
                        }`}>
                        {wsConnected ? <Wifi size={13} /> : <WifiOff size={13} />}
                        {wsConnected ? 'Connected' : 'Disconnected'}
                    </div>
                </div>
            </div>

            {activities.length === 0 ? (
                <div className="bg-slate-900 border border-slate-800 rounded-2xl p-16 text-center">
                    <div className="w-14 h-14 rounded-full bg-blue-900/30 border border-blue-800/50 flex items-center justify-center mx-auto mb-4">
                        <span className="w-3 h-3 bg-blue-400 rounded-full live-dot block" />
                    </div>
                    <p className="text-white font-semibold">Waiting for events...</p>
                    <p className="text-slate-400 text-sm mt-1">Real-time events appear here as they happen</p>
                </div>
            ) : (
                <div className="space-y-2 max-h-[calc(100vh-220px)] overflow-y-auto pr-1">
                    {activities.map((activity) => {
                        const cfg = EVENT_CONFIG[activity.type] || EVENT_CONFIG.FRAUD_FLAGGED
                        const Icon = cfg.icon
                        return (
                            <div
                                key={activity.id}
                                className="slide-in bg-slate-900 border border-slate-800 rounded-2xl p-4 flex items-start gap-3 hover:border-slate-700 transition-colors"
                            >
                                <div className={`p-2.5 rounded-xl border shrink-0 ${cfg.bg}`}>
                                    <Icon size={15} className={cfg.color} />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                        <span className={`text-xs font-semibold ${cfg.color}`}>{cfg.label}</span>
                                        {activity.data?.processing_ms != null && (
                                            <span className="text-xs text-slate-600 font-mono">
                                                {activity.data.processing_ms}ms
                                            </span>
                                        )}
                                    </div>
                                    <p className="text-sm text-slate-300 mt-0.5 leading-relaxed truncate">
                                        {activity.data?.message}
                                    </p>
                                    {activity.data?.cycle_path?.length > 0 && (
                                        <p className="text-xs text-red-400 mt-1 font-mono">
                                            {activity.data.cycle_path.join(' → ')}
                                        </p>
                                    )}
                                    <p className="text-xs text-slate-600 mt-1 font-mono">
                                        {activity.data?.new_user_id?.slice(0, 8)}… → {activity.data?.referrer_id?.slice(0, 8)}…
                                    </p>
                                </div>
                                <span className="text-xs text-slate-600 shrink-0 mt-0.5 font-mono">{activity.ts}</span>
                            </div>
                        )
                    })}
                </div>
            )}
        </div>
    )
}
