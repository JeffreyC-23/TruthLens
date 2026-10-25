// services/guestToken.js — Persist server-issued guest identity for anonymous analyze.

const STORAGE_KEY = 'tl_guest_token'

export function getStoredGuestToken() {
  try {
    return localStorage.getItem(STORAGE_KEY) || ''
  } catch {
    return ''
  }
}

export function setStoredGuestToken(token) {
  try {
    if (token) localStorage.setItem(STORAGE_KEY, token)
  } catch {
    // ignore quota / private mode
  }
}
