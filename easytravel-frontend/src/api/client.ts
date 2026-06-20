import axios from 'axios'
import { useAuthStore } from '@/stores/useAuthStore'
import { showToast } from '@/composables/useToast'

const client = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

client.interceptors.request.use((config) => {
  const authStore = useAuthStore()
  if (authStore.token) {
    config.headers.Authorization = `Bearer ${authStore.token}`
  }
  return config
})

client.interceptors.response.use(
  (response) => {
    const code = response.data?.code
    if (code != null && code !== 0) {
      // Token expired — special handling
      if (code === 40100) {
        handleTokenExpired()
        return Promise.reject(new Error('token_expired'))
      }
      // Other business errors — show toast, then reject
      const msg = response.data?.message || '请求失败'
      showToast(msg, 'error')
      return Promise.reject(new Error(`business_error:${code}`))
    }
    return response
  },
  (error) => {
    if (error.response?.status === 401) {
      handleTokenExpired()
      return Promise.reject(error)
    }
    // Also check for 40100 in error response body
    if (error.response?.data?.code === 40100) {
      handleTokenExpired()
      return Promise.reject(error)
    }
    return Promise.reject(error)
  }
)

function handleTokenExpired() {
  const authStore = useAuthStore()
  authStore.logout()
  showToast('登录已过期，请重新登录', 'warning', 3000)
  setTimeout(() => {
    window.location.href = '/login'
  }, 1500)
}

export default client
