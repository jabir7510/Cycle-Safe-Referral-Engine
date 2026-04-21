import { describe, expect, it } from 'vitest'

import { buildFlow } from './graph.jsx'

describe('graph helpers', () => {
    it('builds deterministic node positions and forward edges', () => {
        const graph = {
            nodes: [
                { user_id: 'root', name: 'Root User', status: 'active', depth: 0, reward_balance: 20 },
                { user_id: 'child', name: 'Child User', status: 'active', depth: 1, reward_balance: 10 },
            ],
            edges: [
                { source: 'root', target: 'child', is_primary: true },
            ],
        }

        const result = buildFlow(graph)

        expect(result.nodes).toHaveLength(2)
        expect(result.nodes[0].position.x).toBe(60)
        expect(result.nodes[1].position.x).toBe(280)
        expect(result.edges[0]).toMatchObject({
            source: 'root',
            target: 'child',
            animated: true,
        })
    })
})
