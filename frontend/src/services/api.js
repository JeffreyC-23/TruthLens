// services/api.js — The single place all HTTP calls to the Django backend live.
// Every component that needs data goes through this file, not fetch() directly.
// This keeps the backend URL and headers in one place — easy to swap for production.

import axios from 'axios'

// Create a reusable axios instance with shared configuration.
// baseURL: reads from a Vite env variable (VITE_API_URL) if set,
//          otherwise falls back to the local Django dev server.
//          To point at a production server, set VITE_API_URL in a .env file.
// headers: tell the backend we're sending and expecting JSON.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: { 'Content-Type': 'application/json' },
})

// analyzeArticle — sends article text to POST /api/analyze/ and returns the result.
export async function analyzeArticle(text) {
  const { data } = await api.post('/analyze/', { text })
  return data
}

// analyzeUrl — POST /api/analyze-url/; server fetches the page and runs the same analysis.
export async function analyzeUrl(pageUrl) {
  const { data } = await api.post('/analyze-url/', { url: pageUrl })
  return data
}

// analyzeImage — sends image file to POST /api/analyze-image/ (multipart). Same response shape as analyzeArticle.
export async function analyzeImage(file) {
  const formData = new FormData()
  formData.append('image', file)
  const { data } = await api.post('/analyze-image/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
