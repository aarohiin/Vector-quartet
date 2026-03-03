import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface UserProfile {
  user_id?: string
  phone_number: string
  age?: number
  gender?: 'male' | 'female' | 'other'
  occupation?: string
  income_annual?: number
  location?: {
    state: string
    district?: string
    block?: string
    village?: string
  }
  education?: string
  caste_category?: 'SC' | 'ST' | 'OBC' | 'GENERAL'
  disability?: boolean
  marital_status?: string
}

export interface Session {
  session_id: string
  language: string
  status: 'ACTIVE' | 'COMPLETED' | 'EXPIRED'
}

interface AppState {
  userProfile: UserProfile | null
  currentSession: Session | null
  language: string
  setUserProfile: (profile: UserProfile) => void
  setCurrentSession: (session: Session) => void
  setLanguage: (lang: string) => void
  clearUserProfile: () => void
}

export const useStore = create<AppState>()(
  persist(
    (set) => ({
      userProfile: null,
      currentSession: null,
      language: 'hi',
      setUserProfile: (profile) => set({ userProfile: profile }),
      setCurrentSession: (session) => set({ currentSession: session }),
      setLanguage: (lang) => set({ language: lang }),
      clearUserProfile: () => set({ userProfile: null }),
    }),
    {
      name: 'bharat-sewa-storage',
    }
  )
)
