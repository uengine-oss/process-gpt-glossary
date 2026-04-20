export type RequestHeaders = Record<string, string>

const DEFAULT_ROBO_API_BASE_URL = 'http://127.0.0.1:5504/robo'
const ROBO_BASE_URL = (import.meta.env.VITE_ROBO_API_BASE_URL || DEFAULT_ROBO_API_BASE_URL).replace(/\/+$/, '')

export interface Glossary {
  id: string
  name: string
  description: string
  type: string
  termCount: number
  createdAt?: string
  updatedAt?: string
}

export interface TermOwner {
  id: string
  name: string
  email?: string
}

export interface TermDomain {
  id: string
  name: string
}

export interface TermTag {
  id: string
  name: string
  color: string
}

export interface TermRelation {
  id: string
  name: string
}

export interface Term {
  id: string
  name: string
  description: string
  status: 'Draft' | 'Pending' | 'Approved' | 'Deprecated'
  synonyms: string[]
  owners: TermOwner[]
  reviewers: TermOwner[]
  domains: TermDomain[]
  tags: TermTag[]
  relatedTerms?: TermRelation[]
  glossaryId?: string
  glossaryName?: string
  createdAt?: string
  updatedAt?: string
}

export interface GlossaryDomain {
  id: string
  name: string
  description?: string
  termCount?: number
}

export interface GlossaryOwner {
  id: string
  name: string
  email?: string
}

export interface GlossaryTag {
  id: string
  name: string
  color: string
  termCount?: number
}

export interface CreateGlossaryRequest {
  name: string
  description?: string
  type?: string
}

export interface CreateTermRequest {
  name: string
  description?: string
  status?: string
  synonyms?: string[]
  relatedTerms?: string[]
  domains?: string[]
  owners?: string[]
  reviewers?: string[]
  tags?: string[]
}

export interface UpdateTermRequest {
  name?: string
  description?: string
  status?: string
  synonyms?: string[]
  relatedTerms?: string[]
  domains?: string[]
  owners?: string[]
  reviewers?: string[]
  tags?: string[]
}

export type BulkFileRole =
  | 'term_source'
  | 'word_dictionary'
  | 'domain_dictionary'
  | 'code_dictionary'
  | 'unknown'

export interface BulkColumnReference {
  source: 'joined'
  file: string
  column: string
  join_rule_index?: number
}

export type BulkColumnSelection = string | BulkColumnReference | null

export interface BulkFileAnalysis {
  filename: string
  headers: string[]
  sample_rows: string[][]
  total_rows: number
  detected_encoding?: string | null
  parse_status: string
  role?: BulkFileRole
  confidence?: number
  column_mapping?: Record<string, string | null>
  unmapped_columns?: string[]
}

export interface BulkJoinRule {
  left_file: string
  left_column: string
  right_file: string
  right_column: string
  join_type: string
  purpose?: string
  confidence?: number
}

export interface BulkUploadResponse {
  session_id: string
  files: BulkFileAnalysis[]
  join_rules: BulkJoinRule[]
  term_source_file: string | null
  no_term_source: boolean
}

export interface BulkConfirmedMapping {
  term_source_file: string
  term_name_column: BulkColumnSelection
  term_description_column: BulkColumnSelection
  term_status_column: BulkColumnSelection
  term_status_fixed: 'Draft' | 'Pending' | 'Approved' | 'Deprecated' | null
  term_synonyms_column: BulkColumnSelection
  term_domains_column: BulkColumnSelection
}

export interface BulkExtractRequest {
  session_id: string
  confirmed_mapping: BulkConfirmedMapping
  confirmed_joins: BulkJoinRule[]
  value_transforms: Record<string, Record<string, string>>
  use_ai_enrichment: boolean
}

export interface BulkTermCandidate {
  row_index: number
  name: string
  description: string
  status: 'Draft' | 'Pending' | 'Approved' | 'Deprecated'
  synonyms: string[]
  domains: string[]
  tags: string[]
  owners?: string[]
  reviewers?: string[]
}

export interface BulkJoinStatistic {
  rule: string
  matched: number
  unmatched: number
  total: number
}

export interface BulkFieldStatistic {
  filled: number
  empty: number
  distribution?: Record<string, number>
}

export interface BulkExtractResponse {
  term_candidates: BulkTermCandidate[]
  total: number
  enriched: boolean
  join_statistics: BulkJoinStatistic[]
  field_statistics: Record<string, BulkFieldStatistic>
  unmapped_columns: string[]
}

export interface BulkImportRequest {
  terms: BulkTermCandidate[]
  unmapped_columns_reminder?: string[]
}

export interface BulkImportResponse {
  batch_id: string
  created: number
  skipped: number
  errors: Array<{ name: string; reason: string }>
  domains_created: number
  domains_existing: number
  unmapped_columns_reminder: string[]
  next_steps: string[]
}

export interface BulkRollbackResponse {
  deleted: number
  batch_id: string
}

export interface BulkExtractStreamEvent {
  event: 'progress' | 'complete'
  data: unknown
}

const asRecord = (value: unknown): Record<string, unknown> =>
  value !== null && typeof value === 'object' ? (value as Record<string, unknown>) : {}

const normalizeStringList = (value: unknown): string[] => {
  if (!Array.isArray(value)) return []

  return value
    .filter((item): item is string => typeof item === 'string')
    .map((item) => item.trim())
    .filter(Boolean)
}

const normalizeDomainList = (value: unknown): TermDomain[] => {
  if (!Array.isArray(value)) return []

  return value.flatMap((item) => {
    if (typeof item === 'string') {
      const name = item.trim()
      return name ? [{ id: name, name }] : []
    }

    const record = asRecord(item)
    const name = typeof record.name === 'string' ? record.name.trim() : ''
    if (!name) return []

    return [
      {
        id: typeof record.id === 'string' && record.id ? record.id : name,
        name,
      },
    ]
  })
}

const normalizeOwnerList = (value: unknown): GlossaryOwner[] => {
  if (!Array.isArray(value)) return []

  return value.flatMap((item) => {
    if (typeof item === 'string') {
      const name = item.trim()
      return name ? [{ id: name, name, email: '' }] : []
    }

    const record = asRecord(item)
    const name = typeof record.name === 'string' ? record.name.trim() : ''
    if (!name) return []

    return [
      {
        id: typeof record.id === 'string' && record.id ? record.id : name,
        name,
        email: typeof record.email === 'string' ? record.email : '',
      },
    ]
  })
}

const normalizeTagList = (value: unknown): GlossaryTag[] => {
  if (!Array.isArray(value)) return []

  return value.flatMap((item) => {
    if (typeof item === 'string') {
      const name = item.trim()
      return name ? [{ id: name, name, color: '#3498db' }] : []
    }

    const record = asRecord(item)
    const name = typeof record.name === 'string' ? record.name.trim() : ''
    if (!name) return []

    return [
      {
        id: typeof record.id === 'string' && record.id ? record.id : name,
        name,
        color: typeof record.color === 'string' && record.color ? record.color : '#3498db',
      },
    ]
  })
}

const normalizeRelatedTerms = (value: unknown): NonNullable<Term['relatedTerms']> => {
  if (!Array.isArray(value)) return []

  return value.flatMap((item) => {
    const record = asRecord(item)
    const id = typeof record.id === 'string' ? record.id : ''
    const name = typeof record.name === 'string' ? record.name.trim() : ''
    return id && name ? [{ id, name }] : []
  })
}

const normalizeGlossary = (value: unknown): Glossary => {
  const record = asRecord(value)

  return {
    id: typeof record.id === 'string' ? record.id : '',
    name: typeof record.name === 'string' ? record.name : '',
    description: typeof record.description === 'string' ? record.description : '',
    type: typeof record.type === 'string' && record.type ? record.type : 'Business',
    termCount: typeof record.termCount === 'number' ? record.termCount : 0,
    createdAt: typeof record.createdAt === 'string' ? record.createdAt : undefined,
    updatedAt: typeof record.updatedAt === 'string' ? record.updatedAt : undefined,
  }
}

const normalizeTerm = (value: unknown): Term => {
  const record = asRecord(value)
  const rawStatus = typeof record.status === 'string' ? record.status : 'Draft'
  const status: Term['status'] =
    rawStatus === 'Pending' || rawStatus === 'Approved' || rawStatus === 'Deprecated'
      ? rawStatus
      : 'Draft'

  return {
    id: typeof record.id === 'string' ? record.id : '',
    name: typeof record.name === 'string' ? record.name : '',
    description: typeof record.description === 'string' ? record.description : '',
    status,
    synonyms: normalizeStringList(record.synonyms),
    owners: normalizeOwnerList(record.owners),
    reviewers: normalizeOwnerList(record.reviewers),
    domains: normalizeDomainList(record.domains),
    tags: normalizeTagList(record.tags),
    relatedTerms: normalizeRelatedTerms(record.relatedTerms),
    glossaryId: typeof record.glossaryId === 'string' ? record.glossaryId : undefined,
    glossaryName: typeof record.glossaryName === 'string' ? record.glossaryName : undefined,
    createdAt: typeof record.createdAt === 'string' ? record.createdAt : undefined,
    updatedAt: typeof record.updatedAt === 'string' ? record.updatedAt : undefined,
  }
}

async function handleHttpError(response: Response): Promise<never> {
  const fallbackMessage = `HTTP ${response.status}`
  const text = await response.text().catch(() => '')

  if (response.status === 404 || response.status === 502 || response.status === 503) {
    throw new Error(
      'ROBO glossary backend is unavailable. Confirm the FastAPI server is running on http://127.0.0.1:5504.'
    )
  }

  try {
    const payload = JSON.parse(text) as Record<string, unknown>
    if (typeof payload.detail === 'string' && payload.detail) {
      throw new Error(payload.detail)
    }
    if (typeof payload.message === 'string' && payload.message) {
      throw new Error(payload.message)
    }
  } catch (error) {
    if (error instanceof Error && error.message !== 'Unexpected end of JSON input') {
      throw error
    }
  }

  throw new Error(text || fallbackMessage)
}

async function postJson<T>(url: string, body: unknown, headers: RequestHeaders): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    await handleHttpError(response)
  }

  return response.json() as Promise<T>
}

async function postFormData<T>(url: string, formData: FormData, headers: RequestHeaders): Promise<T> {
  const requestHeaders = { ...headers }
  delete requestHeaders['Content-Type']

  const response = await fetch(url, {
    method: 'POST',
    headers: requestHeaders,
    body: formData,
  })

  if (!response.ok) {
    await handleHttpError(response)
  }

  return response.json() as Promise<T>
}

async function streamSseFetch(
  url: string,
  headers: RequestHeaders,
  onEvent: (event: BulkExtractStreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(url, {
    method: 'GET',
    headers,
    signal,
  })

  if (!response.ok) {
    await handleHttpError(response)
  }

  const reader = response.body?.getReader()
  if (!reader) {
    throw new Error('SSE response body is not readable.')
  }

  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  let currentEvent = 'message'
  let currentDataLines: string[] = []

  const flushEvent = () => {
    if (currentDataLines.length === 0) return

    const rawData = currentDataLines.join('\n')
    onEvent({
      event: currentEvent as BulkExtractStreamEvent['event'],
      data: JSON.parse(rawData),
    })
    currentEvent = 'message'
    currentDataLines = []
  }

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split(/\r?\n/)
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.trim()) {
          flushEvent()
          continue
        }
        if (line.startsWith('event:')) {
          currentEvent = line.slice(6).trim() || 'message'
          continue
        }
        if (line.startsWith('data:')) {
          currentDataLines.push(line.slice(5).trim())
        }
      }
    }

    if (buffer.trim()) {
      const lines = buffer.split(/\r?\n/)
      for (const line of lines) {
        if (line.startsWith('event:')) {
          currentEvent = line.slice(6).trim() || 'message'
        } else if (line.startsWith('data:')) {
          currentDataLines.push(line.slice(5).trim())
        }
      }
    }

    flushEvent()
  } finally {
    reader.releaseLock()
  }
}

export const glossaryApi = {
  async getGlossaries(headers: RequestHeaders): Promise<{ glossaries: Glossary[] }> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/`, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    const data = (await response.json()) as { glossaries?: unknown[] }
    return {
      glossaries: Array.isArray(data.glossaries) ? data.glossaries.map(normalizeGlossary) : [],
    }
  },

  async createGlossary(
    headers: RequestHeaders,
    data: CreateGlossaryRequest
  ): Promise<{ id: string; name: string }> {
    return postJson<{ id: string; name: string }>(`${ROBO_BASE_URL}/glossary/`, data, headers)
  },

  async getGlossary(headers: RequestHeaders, glossaryId: string): Promise<Glossary> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}`, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    return normalizeGlossary(await response.json())
  },

  async updateGlossary(
    headers: RequestHeaders,
    glossaryId: string,
    data: Partial<CreateGlossaryRequest>
  ): Promise<void> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...headers },
      body: JSON.stringify(data),
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
  },

  async deleteGlossary(headers: RequestHeaders, glossaryId: string): Promise<void> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}`, {
      method: 'DELETE',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
  },

  async getTerms(
    headers: RequestHeaders,
    glossaryId: string,
    options?: { status?: string; search?: string }
  ): Promise<{ terms: Term[] }> {
    const params = new URLSearchParams()
    if (options?.status) params.append('status', options.status)
    if (options?.search) params.append('search', options.search)

    const queryString = params.toString()
    const url = `${ROBO_BASE_URL}/glossary/${glossaryId}/terms${queryString ? `?${queryString}` : ''}`

    const response = await fetch(url, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }

    const data = (await response.json()) as { terms?: unknown[] }
    return {
      terms: Array.isArray(data.terms) ? data.terms.map(normalizeTerm) : [],
    }
  },

  async createTerm(
    headers: RequestHeaders,
    glossaryId: string,
    data: CreateTermRequest
  ): Promise<{ id: string; name: string }> {
    return postJson<{ id: string; name: string }>(
      `${ROBO_BASE_URL}/glossary/${glossaryId}/terms`,
      data,
      headers
    )
  },

  async getTerm(headers: RequestHeaders, glossaryId: string, termId: string): Promise<Term> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}/terms/${termId}`, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    return normalizeTerm(await response.json())
  },

  async updateTerm(
    headers: RequestHeaders,
    glossaryId: string,
    termId: string,
    data: UpdateTermRequest
  ): Promise<void> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}/terms/${termId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...headers },
      body: JSON.stringify(data),
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
  },

  async deleteTerm(headers: RequestHeaders, glossaryId: string, termId: string): Promise<void> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}/terms/${termId}`, {
      method: 'DELETE',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
  },

  async bulkUploadTerms(
    headers: RequestHeaders,
    glossaryId: string,
    files: File[]
  ): Promise<BulkUploadResponse> {
    const formData = new FormData()
    for (const file of files) {
      formData.append('files', file, file.name)
    }

    return postFormData<BulkUploadResponse>(
      `${ROBO_BASE_URL}/glossary/${glossaryId}/terms/bulk-upload`,
      formData,
      headers
    )
  },

  async bulkExtractTerms(
    headers: RequestHeaders,
    glossaryId: string,
    data: BulkExtractRequest
  ): Promise<BulkExtractResponse> {
    return postJson<BulkExtractResponse>(
      `${ROBO_BASE_URL}/glossary/${glossaryId}/terms/bulk-extract`,
      data,
      headers
    )
  },

  async bulkExtractStream(
    headers: RequestHeaders,
    glossaryId: string,
    data: BulkExtractRequest,
    onEvent: (event: BulkExtractStreamEvent) => void,
    options: { signal?: AbortSignal } = {}
  ): Promise<void> {
    const params = new URLSearchParams({
      session_id: data.session_id,
      payload: JSON.stringify({
        confirmed_mapping: data.confirmed_mapping,
        confirmed_joins: data.confirmed_joins,
        value_transforms: data.value_transforms,
      }),
    })

    await streamSseFetch(
      `${ROBO_BASE_URL}/glossary/${glossaryId}/terms/bulk-extract/stream?${params.toString()}`,
      headers,
      onEvent,
      options.signal
    )
  },

  async bulkImportTerms(
    headers: RequestHeaders,
    glossaryId: string,
    data: BulkImportRequest
  ): Promise<BulkImportResponse> {
    return postJson<BulkImportResponse>(
      `${ROBO_BASE_URL}/glossary/${glossaryId}/terms/bulk-import`,
      data,
      headers
    )
  },

  async bulkRollback(
    headers: RequestHeaders,
    glossaryId: string,
    batchId: string
  ): Promise<BulkRollbackResponse> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/${glossaryId}/terms/bulk-rollback/${batchId}`, {
      method: 'DELETE',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    return response.json() as Promise<BulkRollbackResponse>
  },

  async getDomains(headers: RequestHeaders): Promise<{ domains: GlossaryDomain[] }> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/meta/domains`, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    return response.json() as Promise<{ domains: GlossaryDomain[] }>
  },

  async getOwners(headers: RequestHeaders): Promise<{ owners: GlossaryOwner[] }> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/meta/owners`, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    return response.json() as Promise<{ owners: GlossaryOwner[] }>
  },

  async getTags(headers: RequestHeaders): Promise<{ tags: GlossaryTag[] }> {
    const response = await fetch(`${ROBO_BASE_URL}/glossary/meta/tags`, {
      method: 'GET',
      headers,
    })
    if (!response.ok) {
      await handleHttpError(response)
    }
    return response.json() as Promise<{ tags: GlossaryTag[] }>
  },

  async createDomain(
    headers: RequestHeaders,
    data: { name: string; description?: string }
  ): Promise<{ id: string; name: string }> {
    return postJson<{ id: string; name: string }>(`${ROBO_BASE_URL}/glossary/meta/domains`, data, headers)
  },

  async createOwner(
    headers: RequestHeaders,
    data: { name: string; email?: string }
  ): Promise<{ id: string; name: string }> {
    return postJson<{ id: string; name: string }>(`${ROBO_BASE_URL}/glossary/meta/owners`, data, headers)
  },

  async createTag(
    headers: RequestHeaders,
    data: { name: string; color?: string }
  ): Promise<{ id: string; name: string; color: string }> {
    return postJson<{ id: string; name: string; color: string }>(
      `${ROBO_BASE_URL}/glossary/meta/tags`,
      data,
      headers
    )
  },
}
