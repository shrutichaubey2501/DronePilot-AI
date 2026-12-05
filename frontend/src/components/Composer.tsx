type ComposerProps = {
  draft: string
  busy: boolean
  notice: string
  webSearch: boolean
  onDraft: (value: string) => void
  onWebSearch: (value: boolean) => void
  onSubmit: () => void
}

export function Composer({
  draft,
  busy,
  notice,
  webSearch,
  onDraft,
  onWebSearch,
  onSubmit,
}: ComposerProps) {
  return (
    <form
      className="mx-auto w-full max-w-3xl px-4 pb-4"
      onSubmit={(event) => {
        event.preventDefault()
        onSubmit()
      }}
    >
      <div className="flex items-end gap-2 rounded-[28px] border border-[#e5e5e5] bg-white px-3 py-2 shadow-[0_8px_24px_rgba(0,0,0,0.04)]">
        <label className="sr-only" htmlFor="question">
          Message
        </label>
        <textarea
          id="question"
          rows={1}
          value={draft}
          disabled={busy}
          placeholder="Ask about a product"
          className="max-h-40 min-h-10 flex-1 resize-none bg-transparent px-2 py-2 leading-6 outline-none placeholder:text-[#8e8e8e]"
          onChange={(event) => onDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault()
              onSubmit()
            }
          }}
        />
        <button
          type="submit"
          aria-label="Send"
          disabled={busy || draft.trim().length === 0}
          className="mb-1 grid h-8 w-8 place-items-center rounded-full bg-[#0d0d0d] text-white disabled:bg-[#e3e3e3] disabled:text-[#8e8e8e]"
        >
          <span aria-hidden="true">↑</span>
        </button>
      </div>
      {notice && (
        <p className="mt-2 text-center text-xs text-[#8e8e8e]" role="status">
          {notice}
        </p>
      )}
      <label className="mt-2 flex items-center justify-center gap-2 text-xs text-[#6e6e6e]">
        <input
          type="checkbox"
          checked={webSearch}
          disabled={busy}
          onChange={(event) => onWebSearch(event.target.checked)}
        />
        Search the web
      </label>
    </form>
  )
}
