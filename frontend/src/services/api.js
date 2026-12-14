/**
 * Centralized API service for the SkillNova AI backend.
 *
 * The base URL comes from the Vite environment variable
 * `VITE_API_BASE_URL` (see `.env.example`) and falls back to the local
 * FastAPI development server. API base URLs are public client
 * configuration — never put secrets in frontend environment variables
 * or in this file.
 */

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8002'
).replace(/\/+$/, '')

async function request(path, { signal, method = 'GET', body, token } = {}) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: {
        Accept: 'application/json',
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') {
      throw error
    }
    throw new Error(
      `Unable to reach the SkillNova AI backend at ${API_BASE_URL}. ` +
        'Make sure the FastAPI server is running.',
    )
  }

  if (!response.ok) {
    let message = `Request failed (${response.status}).`
    try {
      const body = await response.json()
      message = body?.error?.message ?? message
    } catch {
      // Keep the generic message when the body is not JSON.
    }
    throw new Error(message)
  }

  if (response.status === 204) {
    return null
  }
  return response.json()
}

/** Fetch the backend health status: GET /health */
function fetchHealth(signal) {
  return request('/health', { signal })
}

/**
 * Ask the Python ML backend for project recommendations.
 * POST /recommendations/projects with { interests, skills, preferred_difficulty, limit }
 * (preferred_difficulty may be null). Results currently come from a
 * clearly-labelled SAMPLE dataset on the backend.
 */
function recommendProjects(payload, signal) {
  return request('/recommendations/projects', {
    method: 'POST',
    body: payload,
    signal,
  })
}

/**
 * Ask the backend to build a YouTube Search URL for a topic.
 * GET /tutorials/search?topic=...&language=en|mr|hi&difficulty=Beginner|Intermediate|Advanced
 * Returns { query, youtube_url, provider, message } — results are
 * provided by YouTube Search; no API key is involved.
 */
function searchTutorials({ topic, language, difficulty }, signal) {
  const params = new URLSearchParams()
  params.set('topic', topic)
  if (language) params.set('language', language)
  if (difficulty) params.set('difficulty', difficulty)
  return request(`/tutorials/search?${params.toString()}`, { signal })
}

/**
 * Local AI Assistant (Ollama on the backend machine — free, no API keys).
 * GET /ai/status -> { available, model, installed_models, message }
 * POST /ai/chat { message, language: en|mr|hi } -> { provider, model, language, reply }
 * A 503 response means the local Ollama server/model is unavailable.
 */
function fetchAiStatus(signal) {
  return request('/ai/status', { signal })
}

function chatWithAssistant(payload, signal) {
  return request('/ai/chat', { method: 'POST', body: payload, signal })
}

/**
 * Student authentication (FastAPI + JWT on the backend).
 * POST /auth/signup { name, email, password, confirm_password } -> { access_token, user }
 * POST /auth/login  { email, password, remember_me }            -> { access_token, user }
 * GET  /auth/me (Bearer token)                                  -> user
 * PATCH /auth/me/profile (Bearer token) { account_type, level, interests } -> user
 * The token is a public client credential stored by the app — never a secret.
 */
function signup(payload, signal) {
  return request('/auth/signup', { method: 'POST', body: payload, signal })
}

function login(payload, signal) {
  return request('/auth/login', { method: 'POST', body: payload, signal })
}

function fetchMe(token, signal) {
  return request('/auth/me', { token, signal })
}

function updateProfile(token, payload, signal) {
  return request('/auth/me/profile', { method: 'PATCH', body: payload, token, signal })
}

/** Revoke the current token server-side (secure logout). */
function logout(token, signal) {
  return request('/auth/logout', { method: 'POST', token, signal })
}

/** Always returns the same shape; email_configured reflects server mail
 *  configuration only — never whether the account exists. */
function forgotPassword(email, signal) {
  return request('/auth/forgot-password', { method: 'POST', body: { email }, signal })
}

function resetPassword(token, newPassword, confirmPassword, signal) {
  return request('/auth/reset-password', {
    method: 'POST',
    body: { token, new_password: newPassword, confirm_password: confirmPassword },
    signal,
  })
}

/**
 * Student Dashboard APIs (all JWT-protected except catalog/RAG reads).
 * GET  /studio/search?query&category&difficulty&technology&limit
 * GET  /studio/projects/{id}
 * POST /studio/generate-specification (Bearer) { project_id, language }
 * CRUD /projects (Bearer, owner-scoped)
 * GET  /rag/status, /rag/documents; POST /rag/documents (multipart), /rag/ask
 * GET  /automation/n8n/status, POST /automation/n8n/test (Bearer)
 */
function searchStudioProjects({ query, category, difficulty, technology, limit } = {}, signal) {
  const params = new URLSearchParams()
  if (query) params.set('query', query)
  if (category) params.set('category', category)
  if (difficulty) params.set('difficulty', difficulty)
  if (technology) params.set('technology', technology)
  if (limit) params.set('limit', String(limit))
  const qs = params.toString()
  return request(`/studio/search${qs ? `?${qs}` : ''}`, { signal })
}

function getStudioProject(projectId, signal) {
  return request(`/studio/projects/${encodeURIComponent(projectId)}`, { signal })
}

function generateProjectSpec(token, payload, signal) {
  return request('/studio/generate-specification', { method: 'POST', body: payload, token, signal })
}

function getMyProjects(token, signal) {
  return request('/projects', { token, signal })
}

function createProject(token, payload, signal) {
  return request('/projects', { method: 'POST', body: payload, token, signal })
}

function getMyProject(token, projectId, signal) {
  return request(`/projects/${projectId}`, { token, signal })
}

function updateMyProject(token, projectId, payload, signal) {
  return request(`/projects/${projectId}`, { method: 'PATCH', body: payload, token, signal })
}

function deleteMyProject(token, projectId, signal) {
  return request(`/projects/${projectId}`, { method: 'DELETE', token, signal })
}

function ragStatus(signal) {
  return request('/rag/status', { signal })
}

function listRagDocuments(signal) {
  return request('/rag/documents', { signal })
}

function deleteRagDocument(documentId, signal) {
  return request(`/rag/documents/${encodeURIComponent(documentId)}`, { method: 'DELETE', signal })
}

function askRag(question, topK, signal) {
  return request('/rag/ask', {
    method: 'POST',
    body: { question, top_k: topK ?? undefined },
    signal,
  })
}

async function uploadRagDocument(file, signal) {
  const form = new FormData()
  form.append('file', file)
  let response
  try {
    response = await fetch(`${API_BASE_URL}/rag/documents`, {
      method: 'POST',
      body: form,
      signal,
      headers: { Accept: 'application/json' },
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error(`Unable to reach the SkillNova AI backend at ${API_BASE_URL}.`)
  }
  if (!response.ok) {
    let message = `Upload failed (${response.status}).`
    try {
      const body = await response.json()
      message = body?.error?.message ?? message
    } catch { /* keep generic message */ }
    throw new Error(message)
  }
  return response.json()
}

function n8nStatus(token, signal) {
  return request('/automation/n8n/status', { token, signal })
}

function testN8nConnection(token, signal) {
  return request('/automation/n8n/test', { method: 'POST', token, signal })
}

export {
  API_BASE_URL,
  fetchHealth,
  recommendProjects,
  searchTutorials,
  fetchAiStatus,
  chatWithAssistant,
  signup,
  login,
  fetchMe,
  updateProfile,
  logout,
  forgotPassword,
  resetPassword,
  searchStudioProjects,
  getStudioProject,
  generateProjectSpec,
  getMyProjects,
  createProject,
  getMyProject,
  updateMyProject,
  deleteMyProject,
  ragStatus,
  listRagDocuments,
  deleteRagDocument,
  askRag,
  uploadRagDocument,
  n8nStatus,
  testN8nConnection,
}
