export function buildReferralBreakdown(metrics = {}) {
    return [
        { name: 'Valid', value: metrics.valid_referrals || 0 },
        { name: 'Cycles', value: metrics.cycle_attempts || 0 },
        { name: 'Velocity', value: metrics.velocity_breaches || 0 },
        { name: 'Self-ref', value: metrics.self_referral_attempts || 0 },
    ]
}

export function calculateHealthPct(metrics = {}) {
    if (!metrics.total_users) return 0
    return Math.round(((metrics.active_users || 0) / metrics.total_users) * 100)
}
