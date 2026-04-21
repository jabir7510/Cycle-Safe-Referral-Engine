/**
 * All API call functions — thin wrappers over the axios client.
 * Each returns the `data` property directly for easy use with React Query.
 */
import client from './client'

export const fetchMetrics = () => client.get('/dashboard/metrics').then(r => r.data)
export const fetchTopReferrers = () => client.get('/dashboard/top-referrers').then(r => r.data)
export const fetchFraudFlags = (params) => client.get('/fraud/flags', { params }).then(r => r.data)
export const fetchUserGraph = (userId, depth = 3) =>
    client.get(`/user/${userId}/graph`, { params: { depth } }).then(r => r.data)
export const fetchUserRewards = (userId) => client.get(`/user/${userId}/rewards`).then(r => r.data)
export const fetchRecentUsers = (limit = 20) => client.get('/user/recent', { params: { limit } }).then(r => r.data)
export const claimReferral = (data) => client.post('/referral/claim', data).then(r => r.data)
export const createUser = (data) => client.post('/user/', data).then(r => r.data)
export const loginUser = (data) => client.post('/auth/login', data).then(r => r.data)
export const logoutUser = () => client.post('/auth/logout').then(r => r.data)
