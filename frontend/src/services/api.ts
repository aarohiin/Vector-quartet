import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'https://api.bharatsewa.gov.in/v1'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

// Session APIs
export const createSession = async (userId: string, language: string = 'hi-IN') => {
  const response = await api.post('/sessions', {
    user_id: userId,
    language,
    channel: 'voice'
  })
  return response.data
}

export const getSession = async (sessionId: string) => {
  const response = await api.get(`/sessions/${sessionId}`)
  return response.data
}

// Voice APIs
export const transcribeAudio = async (sessionId: string, audioData: string, language: string = 'hi-IN') => {
  const response = await api.post('/voice/transcribe', {
    session_id: sessionId,
    audio_data: audioData,
    language,
    format: 'ogg'
  })
  return response.data
}

export const synthesizeSpeech = async (text: string, language: string = 'hi-IN', sessionId?: string) => {
  const response = await api.post('/voice/synthesize', {
    text,
    language,
    session_id: sessionId
  })
  return response.data
}

// Eligibility APIs
export const checkEligibility = async (profile: any, userId?: string, language: string = 'hi') => {
  const response = await api.post('/eligibility/check', {
    user_id: userId,
    profile,
    language,
    top_k: 10
  })
  return response.data
}

export const searchSchemes = async (query: string, language: string = 'en') => {
  const response = await api.get('/schemes/search', {
    params: { q: query, language }
  })
  return response.data
}

export const getScheme = async (schemeId: string) => {
  const response = await api.get(`/schemes/${schemeId}`)
  return response.data
}

// User APIs
export const createUser = async (profile: any) => {
  const response = await api.post('/users', profile)
  return response.data
}

export const getUser = async (userId: string) => {
  const response = await api.get(`/users/${userId}`)
  return response.data
}

export const updateUser = async (userId: string, profile: any) => {
  const response = await api.put(`/users/${userId}`, profile)
  return response.data
}

export default api
