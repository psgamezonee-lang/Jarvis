import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { api } from '../services/api'
import type { User } from '../types'

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null

  // Actions
  login: (accessToken: string, refreshToken: string) => Promise<void>
  logout: () => void
  checkAuth: () => Promise<void>
  setUser: (user: User) => void
  setError: (error: string | null) => void
  updateTokens: (accessToken: string, refreshToken: string) => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: true,
      error: null,

      login: async (accessToken: string, refreshToken: string) => {
        set({ accessToken, refreshToken, isLoading: true, error: null })
        api.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`

        try {
          const response = await api.get('/auth/me')
          set({
            user: response.data,
            isAuthenticated: true,
            isLoading: false,
          })
        } catch (error) {
          set({
            isLoading: false,
            error: 'Failed to authenticate',
            isAuthenticated: false,
          })
          throw error
        }
      },

      logout: () => {
        delete api.defaults.headers.common['Authorization']
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
        })
      },

      checkAuth: async () => {
        const { accessToken, refreshToken } = get()

        if (!accessToken) {
          set({ isLoading: false })
          return
        }

        api.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`

        try {
          const response = await api.get('/auth/me')
          set({
            user: response.data,
            isAuthenticated: true,
            isLoading: false,
          })
        } catch (error) {
          // Try to refresh token
          if (refreshToken) {
            try {
              const refreshResponse = await api.post('/auth/refresh', { refresh_token: refreshToken })
              const { access_token, refresh_token } = refreshResponse.data
              api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

              const userResponse = await api.get('/auth/me')
              set({
                user: userResponse.data,
                accessToken: access_token,
                refreshToken: refresh_token,
                isAuthenticated: true,
                isLoading: false,
              })
              return
            } catch {
              // Refresh failed
            }
          }

          // Clear everything
          get().logout()
          set({ isLoading: false })
        }
      },

      setUser: (user: User) => set({ user }),

      setError: (error: string | null) => set({ error }),

      updateTokens: (accessToken: string, refreshToken: string) => {
        api.defaults.headers.common['Authorization'] = `Bearer ${accessToken}`
        set({ accessToken, refreshToken })
      },
    }),
    {
      name: 'jarvis-auth',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
      }),
    }
  )
)