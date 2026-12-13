import type {
  AskResponse,
  DialogDetails,
  DialogHeader,
  GitlabImportPayload,
  QuanOptions,
  RegenerateStrategy,
  ReviewBody,
  ReviewResponse,
  Subanswer
} from './types'

const API_BASE = String(import.meta.env.VITE_API_BASE ?? '/api/v2').replace(/\/$/, '')

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

interface ValidationErrorItem {
  loc?: unknown[]
  msg?: string
  type?: string
}

function formatValidationError(payload: ValidationErrorItem[]): string {
  return payload
    .map((item) => {
      const location = Array.isArray(item.loc) ? item.loc.filter((part) => part !== 'body').join('.') : ''
      const message = item.msg ?? 'Некорректное значение'
      return location ? `${location}: ${message}` : message
    })
    .join('; ')
}

function extractErrorMessage(payload: unknown, status: number): string {
  if (Array.isArray(payload) && payload.length > 0) {
    return formatValidationError(payload as ValidationErrorItem[])
  }
  if (payload && typeof payload === 'object') {
    const record = payload as Record<string, unknown>
    if (typeof record.error === 'string' && record.error.trim()) return record.error
    if (typeof record.message === 'string' && record.message.trim()) return record.message
  }
  if (typeof payload === 'string' && payload.trim()) {
    // Flask в случае необработанной ошибки может вернуть HTML-страницу.
    const text = payload
      .replace(/<script[\s\S]*?<\/script>/gi, ' ')
      .replace(/<style[\s\S]*?<\/style>/gi, ' ')
      .replace(/<[^>]+>/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
    if (text) return text.slice(0, 400)
  }
  return `Ошибка запроса (HTTP ${status})`
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, init)
  } catch {
    throw new ApiError('Не удалось связаться с сервером', 0)
  }

  if (!response.ok) {
    const raw = await response.text()
    let payload: unknown = raw
    try {
      payload = raw ? JSON.parse(raw) : null
    } catch {
      // оставляем текст как есть
    }
    throw new ApiError(extractErrorMessage(payload, response.status), response.status)
  }

  if (response.status === 204) return undefined as T
  const raw = await response.text()
  if (!raw) return undefined as T
  try {
    return JSON.parse(raw) as T
  } catch {
    throw new ApiError('Сервер вернул некорректный JSON', response.status)
  }
}

function jsonInit(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  }
}

export function fetchDialogs(): Promise<DialogHeader[]> {
  return request<DialogHeader[]>('/dialogs')
}

export function fetchDialog(dialogId: number): Promise<DialogDetails> {
  const query = new URLSearchParams({
    include_messages: 'true',
    include_subanswers: 'true'
  })
  return request<DialogDetails>(`/dialogs/${dialogId}?${query.toString()}`)
}

export function createDialog(question: string): Promise<AskResponse> {
  return request<AskResponse>('/dialogs', jsonInit('PUT', { incoming_requests: [question] }))
}

export function askDialog(dialogId: number, question: string): Promise<AskResponse> {
  return request<AskResponse>(`/dialogs/${dialogId}/ask`, jsonInit('POST', { incoming_requests: [question] }))
}

export function reviewDialog(dialogId: number, body: ReviewBody): Promise<ReviewResponse> {
  return request<ReviewResponse>(`/dialogs/${dialogId}/review`, jsonInit('POST', body))
}

export function resetDialog(dialogId: number): Promise<void> {
  return request<void>(`/dialogs/${dialogId}/reset`, { method: 'POST' })
}

export function deleteDialog(dialogId: number): Promise<void> {
  return request<void>(`/dialogs/${dialogId}`, { method: 'DELETE' })
}

export function regenerateSubanswer(
  subansId: number,
  correctQuestion: string | null,
  strategy: RegenerateStrategy
): Promise<Subanswer> {
  return request<Subanswer>(
    `/subanswers/${subansId}/regenerate`,
    jsonInit('POST', { correct_question: correctQuestion, strategy })
  )
}

export function addQuans(questions: string[], answers: string[]): Promise<void> {
  return request<void>('/quans', jsonInit('PUT', { questions, answers }))
}

export function wipeQuans(): Promise<void> {
  return request<void>('/quans', { method: 'DELETE' })
}

export function importQuansFromGitlab(payload: GitlabImportPayload): Promise<void> {
  return request<void>('/quans/import_from_gitlab', jsonInit('PUT', payload))
}

function appendQuanOptions(form: FormData, options: QuanOptions): void {
  form.append('compression_needed', String(options.compression_needed))
  form.append('only_first_quans', String(options.only_first_quans))
  form.append('confidential_included', String(options.confidential_included))
  if (options.compression_threshold !== null) {
    form.append('compression_threshold', String(options.compression_threshold))
  }
}

export function importQuansFromFile(file: File, options: QuanOptions): Promise<void> {
  const form = new FormData()
  form.append('file', file)
  appendQuanOptions(form, options)
  return request<void>('/quans/import_from_file', { method: 'PUT', body: form })
}
