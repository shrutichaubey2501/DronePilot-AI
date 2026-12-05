import type { ChatMessage } from '../types'

type TranscriptProps = {
  messages: ChatMessage[]
  busy: boolean
  onSuggest: (prompt: string) => void
  onRate: (messageId: string, rating: 'up' | 'down') => void
}

const SUGGESTIONS = [
  'What is the endurance of the Northline Scout S1?',
  'Compare the two scout airframes',
  'What training does InsideFPV publish?',
]

export function Transcript({ messages, busy, onSuggest, onRate }: TranscriptProps) {
  if (messages.length === 0) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center px-4">
        <h1 className="max-w-2xl text-center text-[28px] font-medium leading-tight tracking-tight">
          DronePilot AI: Your intelligent partner for every drone need.
        </h1>
        <div className="mt-6 flex max-w-3xl flex-wrap justify-center gap-2">
          {SUGGESTIONS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => onSuggest(prompt)}
              className="rounded-full border border-[#e5e5e5] px-4 py-2 text-sm hover:bg-[#f4f4f4]"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-8">
      {messages.map((message) =>
        message.role === 'user' ? (
          <div key={message.id} className="flex justify-end">
            <p className="max-w-[85%] whitespace-pre-wrap rounded-[24px] bg-[#f4f4f4] px-4 py-2.5 leading-7">
              {message.content}
            </p>
          </div>
        ) : (
          <article key={message.id} className="flex gap-3">
            <div className="mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[#0d0d0d] text-xs text-white">
              D
            </div>
            <div className="min-w-0 flex-1">
              {message.content ? (
                <p className="whitespace-pre-wrap leading-7">{message.content}</p>
              ) : (
                busy && (
                  <p className="flex h-7 items-center gap-1" aria-label="Thinking">
                    <span className="thinking-dot h-1.5 w-1.5 rounded-full bg-[#0d0d0d]" />
                    <span className="thinking-dot h-1.5 w-1.5 rounded-full bg-[#0d0d0d]" />
                    <span className="thinking-dot h-1.5 w-1.5 rounded-full bg-[#0d0d0d]" />
                  </p>
                )
              )}
              {message.citations.length > 0 && (
                <ul className="mt-3 flex flex-wrap gap-2">
                  {message.citations.map((citation) => (
                    <li
                      key={`${message.id}-${citation.source_path}-${citation.title}`}
                      className="rounded-full bg-[#f4f4f4] px-3 py-1 text-xs text-[#6e6e6e]"
                    >
                      {citation.title}
                    </li>
                  ))}
                </ul>
              )}
              {message.id !== 'pending' && message.content && (
                <div className="mt-2 flex gap-1">
                  <button
                    type="button"
                    aria-label="Useful"
                    className="rounded-md px-2 py-1 text-sm text-[#6e6e6e] hover:bg-[#f4f4f4]"
                    onClick={() => onRate(message.id, 'up')}
                  >
                    Useful
                  </button>
                  <button
                    type="button"
                    aria-label="Not useful"
                    className="rounded-md px-2 py-1 text-sm text-[#6e6e6e] hover:bg-[#f4f4f4]"
                    onClick={() => onRate(message.id, 'down')}
                  >
                    Not useful
                  </button>
                </div>
              )}
            </div>
          </article>
        ),
      )}
    </div>
  )
}
