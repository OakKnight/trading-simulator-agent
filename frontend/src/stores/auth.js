import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api/auth'

function getErrorMessage(error, fallbackMessage) {
  const detail = error.response?.data?.detail

  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }

  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => item?.msg || item?.message)
      .filter(Boolean)
      .join('; ') || fallbackMessage
  }

  return fallbackMessage
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  const isAuthenticated = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const username = computed(() => user.value?.username || '')

  function setToken(newToken) {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  function setUser(newUser) {
    user.value = newUser
    localStorage.setItem('user', JSON.stringify(newUser))
  }

  async function login(username, password) {
    try {
      const response = await authApi.login(username, password)
      setToken(response.data.access_token)
      await fetchCurrentUser()
      return { success: true }
    } catch (error) {
      return {
        success: false,
        message: getErrorMessage(error, 'Login failed')
      }
    }
  }

  async function register(username, password, email) {
    try {
      await authApi.register({ username, password, email })
      return await login(username, password)
    } catch (error) {
      return {
        success: false,
        message: getErrorMessage(error, 'Registration failed')
      }
    }
  }

  async function fetchCurrentUser() {
    try {
      const response = await authApi.getCurrentUser()
      setUser(response.data)
    } catch (error) {
      logout()
    }
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  if (token.value) {
    fetchCurrentUser()
  }

  return {
    token,
    user,
    isAuthenticated,
    isAdmin,
    username,
    login,
    register,
    logout,
    fetchCurrentUser
  }
})
