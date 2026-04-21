import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import ReactFlow, {
    Background,
    Controls,
    MiniMap,
    useNodesState,
    useEdgesState,
} from 'reactflow'
import 'reactflow/dist/style.css'
import { fetchUserGraph, fetchTopReferrers } from '../api/dashboard'
import { Search, RefreshCw } from 'lucide-react'
import { buildFlow, DEPTH_COLORS } from '../lib/graph.jsx'

export default function GraphExplorer() {
    const [userId, setUserId] = useState('')
    const [inputId, setInputId] = useState('')
    const [depth, setDepth] = useState(3)
    const [nodes, setNodes, onNodesChange] = useNodesState([])
    const [edges, setEdges, onEdgesChange] = useEdgesState([])

    const { data: topRefs = [] } = useQuery({
        queryKey: ['top-referrers'],
        queryFn: fetchTopReferrers,
    })

    const { data: graphData, isLoading, refetch } = useQuery({
        queryKey: ['graph', userId, depth],
        queryFn: () => fetchUserGraph(userId, depth),
        enabled: !!userId,
    })

    useEffect(() => {
        if (graphData) {
            const { nodes: nextNodes, edges: nextEdges } = buildFlow(graphData)
            setNodes(nextNodes)
            setEdges(nextEdges)
        }
    }, [graphData, setNodes, setEdges])

    const handleSearch = () => setUserId(inputId.trim())

    return (
        <div className="page-shell fade-in">
            <div>
                <span className="eyebrow">Referral DAG</span>
                <h1 className="page-title">Graph Explorer</h1>
                <p className="page-subtitle">Trace referral depth, balances, and flagged branches with deterministic layout.</p>
            </div>

            <div className="flex gap-3 flex-wrap items-center">
                <div className="flex gap-2 flex-1 min-w-64">
                    <input
                        value={inputId}
                        onChange={(event) => setInputId(event.target.value)}
                        onKeyDown={(event) => event.key === 'Enter' && handleSearch()}
                        placeholder="Enter User ID (UUID)..."
                        className="input-field"
                    />
                    <button onClick={handleSearch} className="primary-button whitespace-nowrap">
                        <Search size={14} /> Search
                    </button>
                </div>

                <select value={depth} onChange={(event) => setDepth(Number(event.target.value))} className="input-field max-w-32">
                    {[1, 2, 3, 4, 5].map((value) => (
                        <option key={value} value={value}>Depth: {value}</option>
                    ))}
                </select>

                {topRefs.length > 0 && (
                    <select
                        onChange={(event) => {
                            setUserId(event.target.value)
                            setInputId(event.target.value)
                        }}
                        className="input-field max-w-64"
                        defaultValue=""
                    >
                        <option value="" disabled>Quick-select user</option>
                        {topRefs.map((user) => (
                            <option key={user.user_id} value={user.user_id}>{user.name} ({user.referral_count} refs)</option>
                        ))}
                    </select>
                )}

                {userId && (
                    <button onClick={() => refetch()} className="secondary-button">
                        <RefreshCw size={14} /> Refresh
                    </button>
                )}
            </div>

            <div className="flex gap-4 flex-wrap text-xs text-slate-500">
                {DEPTH_COLORS.slice(0, 4).map((color, index) => (
                    <span key={index} className="flex items-center gap-1.5">
                        <span className="w-3 h-3 rounded" style={{ background: color }} />
                        Depth {index}
                    </span>
                ))}
                <span className="flex items-center gap-1.5">
                    <span className="w-3 h-3 rounded border-2 border-red-500" style={{ background: DEPTH_COLORS[0] }} />
                    Flagged
                </span>
                <span className="flex items-center gap-1.5">
                    <span className="w-8 border-t-2 border-sky-400" />
                    Primary
                </span>
            </div>

            <div className="glass-panel overflow-hidden" style={{ height: 540 }}>
                {!userId ? (
                    <EmptyState icon="🌐" title="Enter a User ID to explore" sub="Use search or quick-select from the current leaderboard." />
                ) : isLoading ? (
                    <EmptyState icon="⏳" title="Loading graph..." sub="Building the referral tree." />
                ) : !graphData || graphData.total_nodes === 0 ? (
                    <EmptyState icon="😶" title="No graph data" sub="This user has no referral connections yet." />
                ) : (
                    <ReactFlow
                        nodes={nodes}
                        edges={edges}
                        onNodesChange={onNodesChange}
                        onEdgesChange={onEdgesChange}
                        fitView
                        fitViewOptions={{ padding: 0.2 }}
                    >
                        <Background color="#1f2f46" gap={24} />
                        <Controls />
                        <MiniMap
                            nodeColor={(node) => node.style?.background || '#64748b'}
                            style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
                        />
                    </ReactFlow>
                )}
            </div>

            {graphData && graphData.total_nodes > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    {[
                        { label: 'Total Nodes', value: graphData.total_nodes },
                        { label: 'Edges', value: graphData.edges.length },
                        { label: 'Max Depth', value: graphData.max_depth },
                    ].map(({ label, value }) => (
                        <div key={label} className="glass-panel p-4 text-center">
                            <p className="text-2xl font-bold text-white tabular-nums">{value}</p>
                            <p className="text-xs text-slate-400 mt-0.5">{label}</p>
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}

function EmptyState({ icon, title, sub }) {
    return (
        <div className="flex items-center justify-center h-full">
            <div className="text-center">
                <div className="text-5xl mb-3">{icon}</div>
                <p className="text-white font-medium">{title}</p>
                <p className="text-slate-500 text-sm mt-1">{sub}</p>
            </div>
        </div>
    )
}
