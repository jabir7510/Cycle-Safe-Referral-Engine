import { useState } from 'react'
import { loginUser } from '../api/dashboard'
import { useAppStore } from '../store/useAppStore'

export default function Login() {
    const { setAuth } = useAppStore()
    const [email, setEmail] = useState('admin@referral.example.com')
    const [password, setPassword] = useState('Referral123!')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')

    const handleSubmit = async (event) => {
        event.preventDefault()
        setLoading(true)
        setError('')
        try {
            const response = await loginUser({ email, password })
            setAuth({ token: response.access_token, user: response.user })
        } catch (err) {
            setError(err.response?.data?.detail || 'Login failed')
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="min-h-screen flex items-center justify-center px-4">
            <form onSubmit={handleSubmit} className="glass-panel w-full max-w-md p-6 space-y-4">
                <div>
                    <span className="eyebrow">Secure Access</span>
                    <h1 className="page-title text-4xl">Login</h1>
                    <p className="page-subtitle">Docker-first admin access for the referral engine.</p>
                </div>
                <input value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" type="email" placeholder="Email" />
                <input value={password} onChange={(e) => setPassword(e.target.value)} className="input-field" type="password" placeholder="Password" />
                {error && <p className="text-sm text-red-400">{error}</p>}
                <button disabled={loading} className="primary-button w-full justify-center">
                    {loading ? 'Signing in...' : 'Sign in'}
                </button>
                <p className="text-xs text-slate-400">Seeded login: admin@referral.example.com / Referral123!</p>
            </form>
        </div>
    )
}
