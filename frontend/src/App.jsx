import { Suspense, lazy, useState } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Sidebar from './components/layout/Sidebar'
import { useWebSocket } from './hooks/useWebSocket'
import { useAppStore } from './store/useAppStore'

const Dashboard = lazy(() => import('./pages/Dashboard'))
const GraphExplorer = lazy(() => import('./pages/GraphExplorer'))
const FraudMonitor = lazy(() => import('./pages/FraudMonitor'))
const ActivityFeed = lazy(() => import('./pages/ActivityFeed'))
const Simulator = lazy(() => import('./pages/Simulator'))
const Login = lazy(() => import('./pages/Login'))

/**
 * Root application component.
 * Sets up routing and initialises the global WebSocket connection.
 */
export default function App() {
    // Initialise the WS feed — runs once at app mount
    useWebSocket()
    const [sidebarOpen, setSidebarOpen] = useState(false)
    const { authToken } = useAppStore()

    if (!authToken) {
        return (
            <BrowserRouter>
                <Suspense fallback={<div className="page-shell"><div className="h-12 w-64 skeleton" /><div className="h-40 skeleton" /><div className="h-72 skeleton" /></div>}>
                    <Login />
                </Suspense>
            </BrowserRouter>
        )
    }

    return (
        <BrowserRouter>
            <div className="app-frame">
                <Sidebar open={sidebarOpen} onToggle={() => setSidebarOpen((open) => !open)} />
                <main className="min-h-screen flex-1 overflow-y-auto">
                    <Suspense fallback={<div className="page-shell"><div className="h-12 w-64 skeleton" /><div className="h-40 skeleton" /><div className="h-72 skeleton" /></div>}>
                        <Routes>
                            <Route path="/" element={<Dashboard />} />
                            <Route path="/graph" element={<GraphExplorer />} />
                            <Route path="/fraud" element={<FraudMonitor />} />
                            <Route path="/feed" element={<ActivityFeed />} />
                            <Route path="/simulate" element={<Simulator />} />
                        </Routes>
                    </Suspense>
                </main>
            </div>
        </BrowserRouter>
    )
}
