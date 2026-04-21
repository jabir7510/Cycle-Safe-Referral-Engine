import axios from 'axios'

/**
 * Axios client pre-configured with base URL and timeout.
 * All API calls should use this instance.
 */
const client = axios.create({
    baseURL: '/api',
    timeout: 15_000,
    headers: { 'Content-Type': 'application/json' },
})

client.interceptors.request.use((config) => {
    const token = window.localStorage.getItem('auth_token')
    if (token) {
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

// Response interceptor for unified error logging
client.interceptors.response.use(
    (res) => res,
    (err) => {
        if (err.response?.status === 401) {
            window.localStorage.removeItem('auth_token')
            window.localStorage.removeItem('auth_user')
        }
        if (err.response) {
            console.error(`API Error ${err.response.status}:`, err.response.data)
        }
        return Promise.reject(err)
    }
)

export default client
