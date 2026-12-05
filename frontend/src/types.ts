export type Citation = {
  title: string
  source_path: string
  authority_level: string
  approval_status: string
}

export type Attribute = {
  name: string
  value_number: number | null
  value_text: string | null
  unit: string | null
}

export type Product = {
  slug: string
  name: string
  summary: string
  approval_status: string
  authority_level: string
  attributes: Attribute[]
}

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations: Citation[]
}
