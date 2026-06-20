import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User, LoginRequest, LoginResult } from '@/types/user'
import { login as apiLogin, logout as apiLogout, getCurrentUser } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(localStorage.getItem('token'))
  const isInitialized = ref(false)
  let initPromise: Promise<void> | null = null

  const isLoggedIn = computed(() => !!token.value && !!user.value)
  const isAdmin = computed(() => user.value?.role === 'ADMIN')

  async function init() {
    if (isInitialized.value) return
    if (initPromise) {
      await initPromise
      return
    }
    initPromise = (async () => {
      if (token.value) {
        try {
          const { data } = await getCurrentUser()
          user.value = data.data
        } catch {
          token.value = null
          user.value = null
          localStorage.removeItem('token')
        }
      }
      isInitialized.value = true
    })()
    await initPromise
  }

  async function login(request: LoginRequest) {
    const { data } = await apiLogin(request)
    const result = data.data as LoginResult
    token.value = result.token
    localStorage.setItem('token', result.token)
    // Fetch full user info after login
    await fetchUser()
  }

  async function fetchUser() {
    try {
      const { data } = await getCurrentUser()
      user.value = data.data
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('token')
    apiLogout().catch(() => {})
  }

  return { user, token, isLoggedIn, isInitialized, isAdmin, init, login, fetchUser, logout }
})
