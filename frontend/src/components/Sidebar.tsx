import type { Product } from '../types'

type SidebarProps = {
  products: Product[]
  sampleData: boolean
  busy: boolean
  onNewChat: () => void
}

export function Sidebar({ products, sampleData, busy, onNewChat }: SidebarProps) {
  return (
    <aside className="hidden w-[260px] shrink-0 flex-col border-r border-[#ececec] bg-[#f9f9f9] md:flex">
      <div className="px-3 pt-3">
        <p className="px-2 pb-2 text-sm font-medium leading-5">
          DronePilot AI: Your intelligent partner for every drone need.
        </p>
        <button
          type="button"
          disabled={busy}
          onClick={onNewChat}
          className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-sm hover:bg-[#ececec] disabled:opacity-40"
        >
          <span aria-hidden="true">+</span>
          New chat
        </button>
      </div>
      <div className="mt-4 min-h-0 flex-1 overflow-y-auto px-3 pb-4">
        <h2 className="px-2 text-xs text-[#6e6e6e]">Specifications</h2>
        <div className="mt-2 space-y-3">
          {products.map((product) => (
            <section key={product.slug} className="rounded-lg px-2 py-2">
              <h3 className="text-sm font-medium">{product.name}</h3>
              <dl className="mt-1 space-y-1 text-xs text-[#6e6e6e]">
                {product.attributes.map((attribute) => (
                  <div key={attribute.name} className="flex justify-between gap-3">
                    <dt>{attribute.name.replaceAll('_', ' ')}</dt>
                    <dd className="text-[#0d0d0d]">
                      {attribute.value_number ?? attribute.value_text ?? 'unknown'}
                      {attribute.unit ? ` ${attribute.unit}` : ''}
                    </dd>
                  </div>
                ))}
              </dl>
            </section>
          ))}
          {products.length === 0 && <p className="px-2 text-sm text-[#6e6e6e]">No records are loaded.</p>}
        </div>
      </div>
      {sampleData && (
        <p className="border-t border-[#ececec] px-4 py-3 text-xs leading-5 text-[#6e6e6e]">
          These specifications are sample records, not the company catalogue.
        </p>
      )}
    </aside>
  )
}
