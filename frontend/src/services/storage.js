// services/storage.js — Private analysis images in Supabase Storage.

import { supabase } from '../lib/supabase'

const BUCKET = 'analysis-images'

export async function uploadAnalysisImage(userId, file) {
  if (!supabase) throw new Error('Storage is not configured.')
  const ext = (file.name.split('.').pop() || 'jpg').toLowerCase().replace(/[^a-z0-9]/g, '') || 'jpg'
  const path = `${userId}/${crypto.randomUUID()}.${ext}`
  const { error } = await supabase.storage.from(BUCKET).upload(path, file, {
    contentType: file.type || 'image/jpeg',
    upsert: false,
  })
  if (error) throw error
  return path
}

export async function getSignedImageUrl(path) {
  if (!supabase || !path) return null
  const { data, error } = await supabase.storage.from(BUCKET).createSignedUrl(path, 3600)
  if (error) return null
  return data?.signedUrl || null
}
