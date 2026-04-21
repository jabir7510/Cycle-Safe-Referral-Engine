/**
 * Global Zustand store.
 *
 * Manages:
 *   activities    — live WebSocket event feed (max 100 entries)
 *   wsConnected   — WebSocket connection status
 *   selectedUserId— graph explorer selected user
 */
import { create } from 'zustand'

const storedToken = typeof window !== 'undefined' ? window.localStorage.getItem('auth_token') : null
const storedUser = typeof window !== 'undefined' ? window.localStorage.getItem('auth_user') : null

export const useAppStore = create((set) => ({
    // ── Live Activity Feed ───────────────────────────────────────────
    activities: [],

    addActivity: (event) =>
        set((state) => ({
            activities: [
                {
                    id: `${Date.now()}-${Math.random()}`,
                    ...event,
                    ts: new Date().toLocaleTimeString(),
                },
                ...state.activities.slice(0, 99), // cap at 100
            ],
        })),

    clearActivities: () => set({ activities: [] }),

    // ── WebSocket ────────────────────────────────────────────────────
    wsConnected: false,
    setWsConnected: (v) => set({ wsConnected: v }),

    authToken: storedToken,
    authUser: storedUser ? JSON.parse(storedUser) : null,
    setAuth: ({ token, user }) => {
        if (typeof window !== 'undefined') {
            window.localStorage.setItem('auth_token', token)
            window.localStorage.setItem('auth_user', JSON.stringify(user))
        }
        set({ authToken: token, authUser: user })
    },
    clearAuth: () => {
        if (typeof window !== 'undefined') {
            window.localStorage.removeItem('auth_token')
            window.localStorage.removeItem('auth_user')
        }
        set({ authToken: null, authUser: null, activities: [], wsConnected: false })
    },

    // ── Graph Explorer ───────────────────────────────────────────────
    selectedUserId: null,
    setSelectedUserId: (id) => set({ selectedUserId: id }),
}))
