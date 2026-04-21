import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { createUser, claimReferral, fetchRecentUsers } from '../api/dashboard'
import { Zap, Play, UserPlus, GitMerge, Copy, Check } from 'lucide-react'

const STATUS_COLORS = {
    valid: 'text-green-400 bg-green-900/30 border-green-700',
    rejected_cycle: 'text-red-400 bg-red-900/30 border-red-700',
    rejected_self: 'text-orange-400 bg-orange-900/30 border-orange-700',
    rejected_velocity: 'text-yellow-400 bg-yellow-900/30 border-yellow-700',
    rejected_duplicate: 'text-blue-400 bg-blue-900/30 border-blue-700',
}

export default function Simulator() {
    const [newEmail, setNewEmail] = useState('')
    const [newName, setNewName] = useState('')
    const [newPassword, setNewPassword] = useState('Referral123!')
    const [referrerCode, setReferrerCode] = useState('')
    const [result, setResult] = useState(null)
    const [userResult, setUserResult] = useState(null)
    const [loading, setLoading] = useState(false)
    const [copied, setCopied] = useState(false)
    const { data: recentUsers = [] } = useQuery({
        queryKey: ['recent-users'],
        queryFn: () => fetchRecentUsers(12),
        refetchInterval: 15_000,
    })

    const handleCreateUser = async () => {
        if (!newEmail || !newName || !newPassword) return
        setLoading(true)
        setResult(null)
        try {
            const user = await createUser({ email: newEmail, name: newName, password: newPassword })
            setUserResult(user)
        } catch (e) {
            setUserResult({ error: e.response?.data?.detail || 'Failed to create user' })
        } finally {
            setLoading(false)
        }
    }

    const handleClaim = async () => {
        if (!userResult?.user_id || !referrerCode) return
        setLoading(true)
        try {
            const res = await claimReferral({
                new_user_id: userResult.user_id,
                referrer_code: referrerCode.trim().toUpperCase(),
                is_primary: true,
            })
            setResult(res)
        } catch (e) {
            setResult({ error: e.response?.data?.detail || 'Failed to claim referral' })
        } finally {
            setLoading(false)
        }
    }

    const copyCode = () => {
        if (userResult?.referral_code) {
            navigator.clipboard.writeText(userResult.referral_code)
            setCopied(true)
            setTimeout(() => setCopied(false), 2000)
        }
    }

    return (
        <div className="p-6 space-y-6 fade-in max-w-5xl">
            {/* Header */}
            <div>
                <h1 className="text-2xl font-bold text-white">Simulator</h1>
                <p className="text-slate-400 text-sm mt-1">Test the referral engine — create users, claim referrals, trigger fraud scenarios</p>
            </div>

            <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
            <div className="space-y-6">
            <Card title={<><UserPlus size={16} className="text-blue-400" /> Step 1: Create New User</>}>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <input
                        value={newName}
                        onChange={(e) => setNewName(e.target.value)}
                        placeholder="Full Name"
                        className="input-field"
                    />
                    <input
                        value={newEmail}
                        onChange={(e) => setNewEmail(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleCreateUser()}
                        placeholder="Email Address"
                        type="email"
                        className="input-field"
                    />
                    <input
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleCreateUser()}
                        placeholder="Password"
                        type="password"
                        className="input-field"
                    />
                </div>
                <button
                    onClick={handleCreateUser}
                    disabled={loading || !newEmail || !newName || !newPassword}
                    className="mt-3 bg-blue-600 hover:bg-blue-700 active:bg-blue-800 disabled:opacity-40 disabled:cursor-not-allowed text-white px-5 py-2.5 rounded-xl text-sm font-medium flex items-center gap-2 transition-colors"
                >
                    <Play size={14} /> {loading ? 'Creating...' : 'Create User'}
                </button>

                {userResult && !userResult.error && (
                    <div className="mt-3 bg-slate-950 rounded-xl p-4 text-xs font-mono space-y-2 border border-slate-800">
                        <p className="text-green-400 font-semibold">✅ User Created</p>
                        <p className="text-slate-400">
                            ID: <span className="text-blue-400 select-all">{userResult.user_id}</span>
                        </p>
                        <div className="flex items-center gap-2">
                            <p className="text-slate-400">
                                Referral Code: <span className="text-yellow-400 font-bold">{userResult.referral_code}</span>
                            </p>
                            <button onClick={copyCode} className="text-slate-500 hover:text-slate-300 transition-colors">
                                {copied ? <Check size={12} className="text-green-400" /> : <Copy size={12} />}
                            </button>
                        </div>
                    </div>
                )}
                {userResult?.error && (
                    <p className="mt-2 text-sm text-red-400">❌ {userResult.error}</p>
                )}
            </Card>

            <Card title={<><GitMerge size={16} className="text-purple-400" /> Step 2: Claim Referral</>}>
                <input
                    value={referrerCode}
                    onChange={(e) => setReferrerCode(e.target.value.toUpperCase())}
                    onKeyDown={(e) => e.key === 'Enter' && handleClaim()}
                    placeholder="Referrer Code (e.g. AB12CD34)"
                    className="input-field font-mono tracking-widest"
                />
                <button
                    onClick={handleClaim}
                    disabled={loading || !userResult?.user_id || !referrerCode}
                    className="mt-3 bg-purple-600 hover:bg-purple-700 active:bg-purple-800 disabled:opacity-40 disabled:cursor-not-allowed text-white px-5 py-2.5 rounded-xl text-sm font-medium flex items-center gap-2 transition-colors"
                >
                    <Zap size={14} /> {loading ? 'Processing...' : 'Claim Referral'}
                </button>

                {result && !result.error && (
                    <div className="mt-3 bg-slate-950 rounded-xl p-4 space-y-3 border border-slate-800">
                        <div className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold border ${STATUS_COLORS[result.status] || 'text-slate-400 bg-slate-800 border-slate-700'}`}>
                            {result.status}
                        </div>
                        <p className="text-sm text-slate-300">{result.message}</p>
                        {result.cycle_path?.length > 0 && (
                            <p className="text-xs text-red-400 font-mono">
                                Cycle: {result.cycle_path.join(' → ')}
                            </p>
                        )}
                        <div className="flex items-center gap-3 text-xs text-slate-500 font-mono">
                            <span>⏱ {result.processing_ms}ms</span>
                            <span>ID: {String(result.referral_id).slice(0, 8)}…</span>
                        </div>
                    </div>
                )}
                {result?.error && (
                    <p className="mt-2 text-sm text-red-400">❌ {result.error}</p>
                )}
            </Card>

            <div className="bg-amber-900/20 border border-amber-800/40 rounded-2xl p-4 text-sm text-amber-300">
                <p className="font-semibold mb-1">💡 Test Fraud Scenarios</p>
                <p className="text-amber-400/80 text-xs leading-relaxed">
                    Create User A → Create User B → B refers A (try A's code as B's referrer) = <strong>cycle detected</strong>.<br />
                    Enter the same referrer code 6+ times within 60s = <strong>velocity breach</strong>.
                </p>
            </div>
            </div>

            <Card title={<><Zap size={16} className="text-cyan-400" /> Seeded Sample Users</>}>
                <div className="space-y-3 text-sm">
                    <p className="text-slate-400">
                        Use these seeded users to test referrals, graph explorer, and rewards. Copy a code, create a new user, and claim it.
                    </p>
                    <div className="space-y-2 max-h-[520px] overflow-y-auto pr-1">
                        {recentUsers.map((user) => (
                            <button
                                key={user.user_id}
                                type="button"
                                onClick={() => setReferrerCode(user.referral_code)}
                                className="w-full rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-left hover:border-slate-700"
                            >
                                <div className="flex items-center justify-between gap-3">
                                    <div>
                                        <p className="font-semibold text-white">{user.name}</p>
                                        <p className="text-xs text-slate-500">{user.email}</p>
                                    </div>
                                    <span className="rounded-full border border-slate-700 px-2 py-1 font-mono text-xs text-yellow-300">
                                        {user.referral_code}
                                    </span>
                                </div>
                                <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-400">
                                    <span>Status: {user.status}</span>
                                    <span>Reward: ₹{Number(user.reward_balance || 0).toFixed(2)}</span>
                                    <span>{user.referrer_name ? `Referred by ${user.referrer_name}` : 'Root user'}</span>
                                </div>
                            </button>
                        ))}
                    </div>
                    <div className="rounded-xl border border-cyan-900/40 bg-cyan-950/20 p-3 text-xs text-cyan-200">
                        Showcase codes: <span className="font-mono">ALICE001</span>, <span className="font-mono">BOB00001</span>, <span className="font-mono">CAROL001</span>, <span className="font-mono">EVE00001</span>, <span className="font-mono">VELO0001</span>.
                    </div>
                </div>
            </Card>
            </div>
        </div>
    )
}

function Card({ title, children }) {
    return (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
            <h2 className="text-white font-semibold flex items-center gap-2 text-sm">{title}</h2>
            {children}
        </div>
    )
}
