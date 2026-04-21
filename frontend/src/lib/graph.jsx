const DEPTH_COLORS = ['#3b82f6', '#14b8a6', '#f59e0b', '#f97316', '#ef4444', '#8b5cf6']

export function buildFlow(graphData) {
    if (!graphData) return { nodes: [], edges: [] }

    const nodesByDepth = new Map()
    for (const node of graphData.nodes) {
        const depth = Number(node.depth || 0)
        const bucket = nodesByDepth.get(depth) || []
        bucket.push(node)
        nodesByDepth.set(depth, bucket)
    }

    const nodes = graphData.nodes.map((node) => {
        const depth = Number(node.depth || 0)
        const siblings = nodesByDepth.get(depth) || []
        const siblingIndex = siblings.findIndex((entry) => entry.user_id === node.user_id)
        const centerOffset = (siblings.length - 1) / 2

        return {
            id: node.user_id,
            type: 'default',
            position: {
                x: depth * 220 + 60,
                y: (siblingIndex - centerOffset) * 130 + 240,
            },
            data: {
                label: (
                    <div style={{ textAlign: 'center' }}>
                        <div style={{ fontWeight: 700, fontSize: 12, letterSpacing: '0.03em' }}>
                            {node.name}
                        </div>
                        <div style={{ fontSize: 10, opacity: 0.78, marginTop: 4 }}>
                            {node.status} · ₹{Number(node.reward_balance || 0).toFixed(0)}
                        </div>
                    </div>
                ),
            },
            style: {
                background: `linear-gradient(135deg, ${DEPTH_COLORS[depth] || '#64748b'}, rgba(15, 23, 42, 0.95))`,
                color: '#f8fafc',
                border: node.status === 'flagged'
                    ? '2px solid rgba(248, 113, 113, 0.95)'
                    : '1px solid rgba(255,255,255,0.14)',
                borderRadius: 18,
                padding: '12px 16px',
                minWidth: 170,
                boxShadow: node.status === 'flagged'
                    ? '0 16px 40px rgba(239, 68, 68, 0.24)'
                    : '0 20px 42px rgba(15, 23, 42, 0.28)',
            },
        }
    })

    const edges = graphData.edges.map((edge) => ({
        id: `${edge.source}-${edge.target}`,
        source: edge.source,
        target: edge.target,
        animated: edge.is_primary,
        style: {
            stroke: edge.is_primary ? '#38bdf8' : '#475569',
            strokeWidth: edge.is_primary ? 2.25 : 1.5,
            strokeDasharray: edge.is_primary ? undefined : '5,5',
        },
        markerEnd: {
            type: 'arrowclosed',
            color: edge.is_primary ? '#38bdf8' : '#475569',
        },
        label: edge.is_primary ? 'primary' : '',
        labelStyle: { fill: '#94a3b8', fontSize: 10 },
    }))

    return { nodes, edges }
}

export { DEPTH_COLORS }
