// services/api.js — The single place all HTTP calls to the Django backend live.

import axios from 'axios'
import { supabase } from '../lib/supabase'
import { getStoredGuestToken, setStoredGuestToken } from './guestToken'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: { 'Content-Type': 'application/json' },
})

let guestSessionPromise = null

async function ensureGuestToken() {
  const existing = getStoredGuestToken()
  if (existing) return existing
  if (!guestSessionPromise) {
    guestSessionPromise = api
      .post('/guest/session/')
      .then(({ data }) => {
        const token = data?.guest_token || ''
        if (token) setStoredGuestToken(token)
        return token
      })
      .finally(() => {
        guestSessionPromise = null
      })
  }
  return guestSessionPromise
}

api.interceptors.request.use(async (config) => {
  const url = config.url || ''
  const isGuestSession = url.includes('/guest/session/')

  if (supabase) {
    const { data: { session } } = await supabase.auth.getSession()
    if (session?.access_token) {
      config.headers.Authorization = `Bearer ${session.access_token}`
    }
  }

  const hasBearer = Boolean(config.headers?.Authorization)
  if (!hasBearer && !isGuestSession) {
    const guest = await ensureGuestToken()
    if (guest) config.headers['X-Guest-Token'] = guest
  }

  if (config.data instanceof FormData) {
    delete config.headers['Content-Type']
  }
  return config
})

export async function analyzeArticle(text) {
  const { data } = await api.post('/analyze/', { text })
  return data
}

export async function analyzeUrl(pageUrl) {
  const { data } = await api.post('/analyze-url/', { url: pageUrl })
  return data
}

export async function analyzeImage(file) {
  const formData = new FormData()
  formData.append('image', file)
  const { data } = await api.post('/analyze-image/', formData)
  return data
}

export async function analyzeVideo({ file, pageUrl }) {
  const formData = new FormData()
  if (file) formData.append('video', file)
  if (pageUrl) formData.append('url', pageUrl)
  const { data } = await api.post('/analyze-video/', formData, { timeout: 180000 })
  return data
}

export async function fetchGuestQuota() {
  const { data } = await api.get('/guest/quota/')
  return data
}

export async function fetchAdminMe() {
  const { data } = await api.get('/admin/me/')
  return data
}

export async function fetchUsageSummary({ from, to } = {}) {
  const { data } = await api.get('/admin/usage/summary/', {
    params: { from: from || undefined, to: to || undefined },
  })
  return data
}

export async function setAccountHold({ action, user_id, guest_id } = {}) {
  const { data } = await api.post('/admin/holds/', {
    action,
    user_id: user_id || undefined,
    guest_id: guest_id || undefined,
  })
  return data
}

export async function fetchUsageEvents({ user_id, guest_id, page, from, to } = {}) {
  const { data } = await api.get('/admin/usage/events/', {
    params: {
      user_id: user_id || undefined,
      guest_id: guest_id || undefined,
      page: page || undefined,
      from: from || undefined,
      to: to || undefined,
    },
  })
  return data
}

export async function listConversations() {
  const { data } = await api.get('/conversations/')
  return data
}

export async function getConversation(id) {
  const { data } = await api.get(`/conversations/${id}/`)
  return data
}

export function localMediaUrl(imagePath) {
  const name = String(imagePath || '').replace(/^local\//, '')
  const base = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')
  return `${base}/media/${name}/`
}

export async function uploadLocalAnalysisImage(file) {
  const form = new FormData()
  form.append('image', file)
  const { data } = await api.post('/media/', form, {
    headers: { 'Content-Type': null },
  })
  return data.image_path || ''
}

export async function saveConversation({
  title,
  page_title,
  input_type,
  content,
  input_url,
  image_path,
  preview_paths,
  result,
}) {
  const { data } = await api.post('/conversations/', {
    title: title || '',
    page_title: page_title || result?.page_title || '',
    input_type,
    content: content || '',
    input_url: input_url || '',
    image_path: image_path || '',
    preview_paths: Array.isArray(preview_paths) ? preview_paths : [],
    consensus: result?.consensus || {},
    individual: result?.individual || [],
  })
  return data
}

export async function renameConversation(id, title) {
  const { data } = await api.patch(`/conversations/${id}/`, { title })
  return data
}

export async function deleteConversation(id) {
  await api.delete(`/conversations/${id}/`)
}

export async function postFollowup(id, content) {
  const { data } = await api.post(`/conversations/${id}/messages/`, { content })
  return data
}

export async function fetchSettingsStatus() {
  const { data } = await api.get('/settings/status/')
  return data
}

export async function saveSettingsKeys(payload) {
  const { data } = await api.put('/settings/keys/', payload)
  return data
}

export async function fetchSettingsSpend() {
  const { data } = await api.get('/settings/spend/')
  return data
}
