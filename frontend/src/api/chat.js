import { useAuthStore } from '@/stores/auth'

const BASE = '/api/chat'

function authHeaders() {
  const token = useAuthStore().token
  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  }
}

export async function* streamChat(message, conversationId = null, settings = {}) {
  const response = await fetch(BASE, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
      ...settings,
    }),
  })

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: 'Request failed' }))
    throw new Error(err.detail || 'Chat request failed')
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      let currentEvent = null
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim()
        } else if (line.startsWith('data: ') && currentEvent) {
          try {
            const data = JSON.parse(line.slice(6))
            // US 5.5: include event type so callers can handle 'suggestion' events
            yield { event: currentEvent, data, _raw: line.slice(6) }
          } catch {
          }
          currentEvent = null
        }
      }
    }
  } finally {
    reader.releaseLock()
  }
}

export async function getConversations(page = 1, pageSize = 20) {
  const res = await fetch(`${BASE}/conversations?page=${page}&page_size=${pageSize}`, {
    headers: authHeaders(),
  })
  if (!res.ok) throw new Error('Failed to fetch conversations')
  return res.json()
}

export async function getConversation(id) {
  const res = await fetch(`${BASE}/conversations/${id}`, {
    headers: authHeaders(),
  })
  if (!res.ok) throw new Error('Failed to fetch conversation')
  return res.json()
}

export async function deleteConversation(id) {
  const res = await fetch(`${BASE}/conversations/${id}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  if (!res.ok) throw new Error('Failed to delete conversation')
  return res.json()
}

// --- US 5.5: Trading Suggestion API ---

export async function confirmSuggestion(convId, suggestionId) {
  const res = await fetch(`${BASE}/conversations/${convId}/suggestions/${suggestionId}/confirm`, {
    method: 'POST',
    headers: authHeaders(),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Confirm failed' }))
    throw new Error(err.detail || 'Failed to confirm suggestion')
  }
  return res.json()
}

export async function ignoreSuggestion(suggestionId) {
  const res = await fetch(`${BASE}/suggestions/${suggestionId}/ignore`, {
    method: 'POST',
    headers: authHeaders(),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Ignore failed' }))
    throw new Error(err.detail || 'Failed to ignore suggestion')
  }
  return res.json()
}
