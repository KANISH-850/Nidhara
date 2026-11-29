import { create } from 'zustand'

export interface UserInfo {
  id: string
  email: string
  full_name: string
  role: 'MSME_OWNER' | 'ADMIN' | 'REVIEWER'
  preferred_language: string
  business_id?: string | null
  business_name?: string | null
  onboarding_completed?: boolean
}

interface AuthState {
  user: UserInfo | null
  loading: boolean
  setUser: (user: UserInfo | null) => void
  setLoading: (loading: boolean) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,
  setUser: (user) => set({ user, loading: false }),
  setLoading: (loading) => set({ loading }),
  logout: () => set({ user: null, loading: false }),
}))
