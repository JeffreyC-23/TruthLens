import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 90000, // 90 s — LLM fan-out can be slow
})

// Normalize all error responses to a simple Error with a human-readable message.
// This means callers never need to inspect err.response.data themselves.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isCancel(error)) return Promise.reject(error)
    const data = error.response?.data
    const message =
      data?.error ||
      data?.text?.[0] ||
      data?.url?.[0] ||
      data?.image?.[0] ||
      error.message ||
      'Something went wrong. Is the backend running?'
    return Promise.reject(new Error(message))
  }
)

export async function analyzeArticle(text, signal) {
  const { data } = await api.post('/analyze/', { text }, { signal })
  return data
}

export async function analyzeUrl(pageUrl, signal) {
  const { data } = await api.post('/analyze-url/', { url: pageUrl }, { signal })
  return data
}

export async function analyzeImage(file, signal) {
  const formData = new FormData()
  formData.append('image', file)
  // Do NOT set Content-Type manually — axios sets it with the correct boundary automatically
  const { data } = await api.post('/analyze-image/', formData, { signal })
  return data
}
