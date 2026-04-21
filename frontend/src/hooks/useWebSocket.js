/**
 * useWebSocket — connects to /ws/dashboard and pushes events into the Zustand store.
 *
 * Features:
 *   - Auto-reconnect with 3s delay on disconnect
 *   - Cleans up timeout and socket on unmount
 *   - Updates wsConnected state in the global store
 */
import { useEffect, useRef } from 'react'
import { useAppStore } from '../store/useAppStore'

export function useWebSocket() {
    const wsRef = useRef(null)
    const reconnectRef = useRef(null)
    const { addActivity, setWsConnected, authToken } = useAppStore()

    const connect = () => {
        if (!authToken) return
        const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
        const url = `${protocol}://${window.location.host}/ws/dashboard?token=${encodeURIComponent(authToken)}`
        const ws = new WebSocket(url)

        ws.onopen = () => {
            setWsConnected(true)
            if (reconnectRef.current) {
                clearTimeout(reconnectRef.current)
                reconnectRef.current = null
            }
            console.info('[WS] Connected to dashboard feed')
        }

        ws.onmessage = (e) => {
            try {
                const event = JSON.parse(e.data)
                addActivity(event)
            } catch (err) {
                console.warn('[WS] Unparseable message:', e.data)
            }
        }

        ws.onclose = () => {
            setWsConnected(false)
            console.info('[WS] Disconnected — reconnecting in 3s')
            reconnectRef.current = setTimeout(connect, 3_000)
        }

        ws.onerror = () => ws.close()
        wsRef.current = ws
    }

    useEffect(() => {
        connect()
        return () => {
            if (reconnectRef.current) clearTimeout(reconnectRef.current)
            if (wsRef.current) wsRef.current.close()
        }
    }, [authToken]) // eslint-disable-line react-hooks/exhaustive-deps
}
