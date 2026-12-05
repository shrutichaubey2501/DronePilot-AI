import { useEffect, useRef, useState } from 'react'
import { applyEvent, createSession, ensureSession, loadProducts, sendFeedback, sendMessage } from './api'
import { Composer } from './components/Composer'
import { Sidebar } from './components/Sidebar'
import { Transcript } from './components/Transcript'
import type { ChatMessage, Product } from './types'

const WEB_KEY = 'catalogue-web-search'

export default function App() {
  const [products, setProducts] = useState<Product[]>([])
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [webSearch, setWebSearch] = useState(() => sessionStorage.getItem(WEB_KEY) === 'true')
  const token = useRef('')
  const bottom = useRef<HTMLDivElement>(null)

  useEffect(() => {
    void Promise.all([ensureSession(), loadProducts()])
      .then(([session, records]) => {
        token.current = session.token
        setProducts(records)
      })
      .catch((reason: unknown) => {
        setNotice(reason instanceof Error ? reason.message : 'The catalogue could not be opened.')
      })
  }, [])

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: 'end' })
  }, [messages, busy])

  async function submit(text?: string) {
    const question = (text ?? draft).trim()
    if (!question || busy) {
      return
    }
    setDraft('')
    setNotice('')
    setBusy(true)
    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: 'user', content: question, citations: [] },
      { id: 'pending', role: 'assistant', content: '', citations: [] },
    ])
    try {
      if (!token.current) {
        const session = await ensureSession()
        token.current = session.token
      }
      await sendMessage(token.current, question, webSearch, (event) => {
        if (event.event === 'error') {
          setNotice(String(event.data.message ?? 'The reply failed.'))
        }
        setMessages((current) => applyEvent(current, event))
      })
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'The reply failed.')
    } finally {
      setBusy(false)
    }
  }

  async function startNewChat() {
    if (busy) {
      return
    }
    setMessages([])
    setDraft('')
    setNotice('')
    try {
      const session = await createSession()
      token.current = session.token
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'A new chat could not be started.')
    }
  }

  async function rate(messageId: string, rating: 'up' | 'down') {
    try {
      await sendFeedback(token.current, messageId, rating)
      setNotice(rating === 'up' ? 'Marked useful' : 'Marked not useful')
    } catch (reason) {
      setNotice(reason instanceof Error ? reason.message : 'Feedback was not recorded.')
    }
  }

  const sampleData = products.some((product) => product.approval_status === 'fixture')

  return (
    <div className="flex h-dvh bg-white text-[#0d0d0d]">
      <Sidebar products={products} sampleData={sampleData} busy={busy} onNewChat={() => void startNewChat()} />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-[#ececec] px-3 py-2 md:hidden">
          <p className="min-w-0 text-sm font-medium leading-5">
            DronePilot AI: Your intelligent partner for every drone need.
          </p>
          <button
            type="button"
            disabled={busy}
            onClick={() => void startNewChat()}
            className="shrink-0 whitespace-nowrap rounded-lg px-2 py-1 text-sm hover:bg-[#f4f4f4] disabled:opacity-40"
          >
            New chat
          </button>
        </header>
        <main className="flex min-h-0 flex-1 flex-col overflow-y-auto" aria-live="polite">
          <Transcript
            messages={messages}
            busy={busy}
            onSuggest={(prompt) => void submit(prompt)}
            onRate={(messageId, rating) => void rate(messageId, rating)}
          />
          <div ref={bottom} />
        </main>
        <Composer
          draft={draft}
          busy={busy}
          notice={notice || (sampleData ? 'Answers use the loaded sample records.' : '')}
          webSearch={webSearch}
          onDraft={setDraft}
          onWebSearch={(value) => {
            sessionStorage.setItem(WEB_KEY, String(value))
            setWebSearch(value)
          }}
          onSubmit={() => void submit()}
        />
      </div>
    </div>
  )
}
