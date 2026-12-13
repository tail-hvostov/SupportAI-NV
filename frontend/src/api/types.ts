export type DialogState = 'await_asking' | 'subanswer_review'

export interface DialogHeader {
  dialog_id: number
  dialog_state: DialogState
}

export interface DialogMessage {
  content: string
  origin: 'SUPPORT' | 'USER'
}

export interface Subanswer {
  subans_id: number
  question: string
  answer: string
}

export interface DialogDetails extends DialogHeader {
  messages: DialogMessage[] | null
  subanswers: Subanswer[] | null
}

export interface AskResponse extends DialogHeader {
  subanswers: Subanswer[]
}

export interface AskBody {
  incoming_requests: string[]
}

export type RegenerateStrategy = 'fine' | 'sampling'

export type ReviewSubanswerMark = 'approved' | 'confirmed' | 'replaced'

export interface ReviewSubanswerItem {
  subans_id: number
  mark: ReviewSubanswerMark
  correct_question: string | null
  correct_answer: string | null
}

export interface ReviewParagraphItem {
  text: string
}

export type ReviewContentItem = ReviewSubanswerItem | ReviewParagraphItem

export interface ReviewBody {
  split_complete: boolean
  content: ReviewContentItem[]
}

export interface ReviewResponse extends DialogHeader {
  full_answer: string
}

export interface GitlabImportPayload {
  url: string
  token: string
  compression_needed: boolean
  compression_threshold: number | null
  only_first_quans: boolean
  confidential_included: boolean
}

export interface QuanOptions {
  compression_needed: boolean
  compression_threshold: number | null
  only_first_quans: boolean
  confidential_included: boolean
}
