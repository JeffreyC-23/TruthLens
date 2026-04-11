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
// The backend validates the text, runs the AI analysis, and responds with:
//   { label, stress_score, confidence, explanation, suspicious_claims, risky_phrases, recommendation }
// Throws an axios error if the request fails, which Home.jsx catches and displays.
export async function analyzeArticle(text) {
  const { data } = await api.post('/analyze/', { text })
  return data
}

export async function checkLogin(username, password) {
  const { data } = await api.post('/login/', { username, password })
  return data
}
