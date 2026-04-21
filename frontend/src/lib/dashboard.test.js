import { describe, expect, it } from 'vitest'

import { buildReferralBreakdown, calculateHealthPct } from './dashboard'

describe('dashboard helpers', () => {
    it('builds the referral breakdown from metrics', () => {
        expect(buildReferralBreakdown({
            valid_referrals: 12,
            cycle_attempts: 2,
            velocity_breaches: 1,
            self_referral_attempts: 3,
        })).toEqual([
            { name: 'Valid', value: 12 },
            { name: 'Cycles', value: 2 },
            { name: 'Velocity', value: 1 },
            { name: 'Self-ref', value: 3 },
        ])
    })

    it('calculates the active health percentage', () => {
        expect(calculateHealthPct({ total_users: 40, active_users: 35 })).toBe(88)
        expect(calculateHealthPct({ total_users: 0, active_users: 0 })).toBe(0)
    })
})
