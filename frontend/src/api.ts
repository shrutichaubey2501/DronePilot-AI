import type { ChatMessage, Citation, Product } from './types'

const SESSION_KEY = 'catalogue-session'

type Session = {
  session_id: string
  token: string
}

type ServerEvent = {
  event: string
  data: Record<string, unknown>
}

export async function loadProducts(): Promise<Product[]> {
  const response = await fetch('/api/v1/products')
  if (!response.ok) {
    throw new Error('The product records could not be loaded.')
  }
  const body = (await response.json()) as { products: Product[] }
  return body.products
}

export async function ensureSession(): Promise<Session> {
  const saved = sessionStorage.getItem(SESSION_KEY)
  if (saved) {
    return JSON.parse(saved) as Session
  }
  return createSession()
}

export async function createSession(): Promise<Session> {
  const response = await fetch('/api/v1/sessions', { method: 'POST' })
  if (!response.ok) {
    throw new Error('A session could not be started.')
  }
  const session = (await response.json()) as Session
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(session))
  return session
}

export async function sendMessage(
  token: string,
  message: string,
  webSearchEnabled: boolean,
  onEvent: (event: ServerEvent) => void,
): Promise<void> {
  const response = await fetch('/api/v1/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Session-Token': token,
    },
    body: JSON.stringify({
      message,
      client_request_id: crypto.randomUUID(),
      web_search_enabled: webSearchEnabled,
    }),
  })
  if (response.status === 401) {
    sessionStorage.removeItem(SESSION_KEY)
    throw new Error('The session expired. Send the question again.')
  }
  if (!response.ok || response.body === null) {
    throw new Error('The assistant could not accept that question.')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const chunk = await reader.read()
    if (chunk.done) {
      break
    }
    buffer += decoder.decode(chunk.value, { stream: true })
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop() ?? ''
    for (const block of blocks) {
      const parsed = parseSseBlock(block)
      if (parsed) {
        onEvent(parsed)
      }
    }
  }
}

export function parseSseBlock(block: string): ServerEvent | null {
  let event = 'message'
  const dataLines: string[] = []
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) {
      event = line.slice(6).trim()
    } else if (line.startsWith('data:')) {
      dataLines.push(line.slice(5).trim())
    }
  }
  if (dataLines.length === 0) {
    return null
  }
  return { event, data: JSON.parse(dataLines.join('\n')) as Record<string, unknown> }
}

export function applyEvent(messages: ChatMessage[], event: ServerEvent): ChatMessage[] {
  const last = messages[messages.length - 1]
  if (!last || last.role !== 'assistant') {
    return messages
  }
  const updated: ChatMessage = { ...last, citations: [...last.citations] }
  if (event.event === 'token') {
    updated.content += String(event.data.text ?? '')
  } else if (event.event === 'citation') {
    updated.citations = [...updated.citations, event.data as Citation]
  } else if (event.event === 'final' && typeof event.data.message_id === 'string') {
    updated.id = event.data.message_id
  } else if (event.event === 'error') {
    updated.content = String(event.data.message ?? 'The reply failed.')
  }
  return [...messages.slice(0, -1), updated]
}

export async function sendFeedback(token: string, messageId: string, rating: 'up' | 'down'): Promise<void> {
  const response = await fetch('/api/v1/feedback', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Session-Token': token,
    },
    body: JSON.stringify({ message_id: messageId, rating }),
  })
  if (!response.ok) {
    throw new Error('Feedback was not recorded.')
  }
}
