/**
 * MetricCard — reusable KPI card component.
 *
 * Props:
 *   label  — metric name
 *   value  — display value (string or number)
 *   sub    — optional subtitle
 *   color  — accent color key (blue | green | red | yellow | purple | indigo)
 *   icon   — Lucide icon component
 *   trend  — optional +/- string shown below value
 */
import clsx from 'clsx'

const COLORS = {
    blue: 'text-blue-400   bg-blue-400/10   border-blue-500/20',
    green: 'text-green-400  bg-green-400/10  border-green-500/20',
    red: 'text-red-400    bg-red-400/10    border-red-500/20',
    yellow: 'text-yellow-400 bg-yellow-400/10 border-yellow-500/20',
    purple: 'text-purple-400 bg-purple-400/10 border-purple-500/20',
    indigo: 'text-indigo-400 bg-indigo-400/10 border-indigo-500/20',
}

const OVERLAYS = {
    blue: 'from-sky-300/0 via-sky-300/5 to-sky-300/10',
    green: 'from-emerald-300/0 via-emerald-300/5 to-emerald-300/10',
    red: 'from-rose-300/0 via-rose-300/5 to-rose-300/10',
    yellow: 'from-amber-300/0 via-amber-300/5 to-amber-300/10',
    purple: 'from-fuchsia-300/0 via-fuchsia-300/5 to-fuchsia-300/10',
    indigo: 'from-indigo-300/0 via-indigo-300/5 to-indigo-300/10',
}

export default function MetricCard({ label, value, sub, color = 'blue', icon: Icon, trend }) {
    const colorCls = COLORS[color] || COLORS.blue
    const overlayCls = OVERLAYS[color] || OVERLAYS.blue

    return (
        <div className={clsx(
            'relative overflow-hidden rounded-2xl p-5',
            'glass-panel',
            'hover:border-white/15 transition-colors duration-200',
            'fade-in'
        )}>
            {/* Subtle glow on hover */}
            <div className={clsx(
                'absolute inset-0 opacity-0 hover:opacity-100 transition-opacity duration-300 rounded-2xl',
                'bg-gradient-to-br',
                overlayCls
            )} />

            <div className="relative flex items-start gap-4">
                {Icon && (
                    <div className={clsx(
                        'p-2.5 rounded-xl border shrink-0',
                        colorCls
                    )}>
                        <Icon size={18} />
                    </div>
                )}

                <div className="flex-1 min-w-0">
                    <p className="text-slate-400 text-xs font-semibold uppercase tracking-widest truncate">
                        {label}
                    </p>
                    <p className="text-2xl font-bold text-white mt-0.5 tabular-nums">
                        {value ?? '—'}
                    </p>
                    {sub && (
                        <p className="text-xs text-slate-500 mt-0.5 truncate">{sub}</p>
                    )}
                    {trend && (
                        <p className={clsx('text-xs font-medium mt-1', trend.startsWith('+') ? 'text-green-400' : 'text-red-400')}>
                            {trend}
                        </p>
                    )}
                </div>
            </div>
        </div>
    )
}
