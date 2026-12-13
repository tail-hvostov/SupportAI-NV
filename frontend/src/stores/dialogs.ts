import { reactive } from 'vue'
import * as api from '../api/client'
import { ApiError } from '../api/client'
import type {
  DialogDetails,
  DialogHeader,
  RegenerateStrategy,
  ReviewContentItem,
  ReviewSubanswerMark,
  Subanswer
} from '../api/types'
import { errorMessage, notify } from '../ui/toast'

export type DraftMark = 'rejected' | ReviewSubanswerMark

export interface DraftSubanswer {
  kind: 'subanswer'
  uid: string
  subans_id: number
  question: string
  answer: string
  mark: DraftMark
}

export interface DraftParagraph {
  kind: 'paragraph'
  uid: string
  text: string
}

export type DraftItem = DraftSubanswer | DraftParagraph

interface DialogsState {
  dialogs: DialogHeader[]
  selectedId: number | null
  details: DialogDetails | null
  draft: DraftItem[]
  listLoading: boolean
  detailsLoading: boolean
  busy: boolean
  regeneratingId: number | null
}

export const dialogsState = reactive<DialogsState>({
  dialogs: [],
  selectedId: null,
  details: null,
  draft: [],
  listLoading: false,
  detailsLoading: false,
  busy: false,
  regeneratingId: null
})

let uidCounter = 0
let detailsRequest = 0

function nextUid(): string {
  uidCounter += 1
  return `draft-${uidCounter}`
}

function syncHeader(details: DialogDetails): void {
  const header = dialogsState.dialogs.find((item) => item.dialog_id === details.dialog_id)
  if (header) {
    header.dialog_state = details.dialog_state
  }
}

function buildDraft(subanswers: Subanswer[] | null): DraftItem[] {
  if (!subanswers) return []
  return subanswers.map((subanswer) => ({
    kind: 'subanswer',
    uid: nextUid(),
    subans_id: subanswer.subans_id,
    question: subanswer.question,
    answer: subanswer.answer,
    mark: 'confirmed'
  }))
}

function handleLoadError(error: unknown): void {
  notify(errorMessage(error), 'error')
  if (error instanceof ApiError && error.status === 404) {
    dialogsState.selectedId = null
    dialogsState.details = null
    dialogsState.draft = []
    void loadDialogs()
  }
}

export async function loadDialogs(): Promise<void> {
  dialogsState.listLoading = true
  try {
    dialogsState.dialogs = await api.fetchDialogs()
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    dialogsState.listLoading = false
  }
}

export async function reloadDetails(dialogId?: number): Promise<void> {
  const id = dialogId ?? dialogsState.selectedId
  if (id === null) return

  const requestId = ++detailsRequest
  dialogsState.detailsLoading = true
  try {
    const details = await api.fetchDialog(id)
    if (requestId !== detailsRequest || dialogsState.selectedId !== id) return
    dialogsState.details = details
    dialogsState.draft = buildDraft(details.subanswers)
    syncHeader(details)
  } catch (error) {
    if (requestId === detailsRequest) handleLoadError(error)
  } finally {
    if (requestId === detailsRequest) dialogsState.detailsLoading = false
  }
}

export async function selectDialog(dialogId: number): Promise<void> {
  if (dialogsState.selectedId === dialogId && dialogsState.details) return
  dialogsState.selectedId = dialogId
  dialogsState.details = null
  dialogsState.draft = []
  await reloadDetails(dialogId)
}

export function clearSelection(): void {
  dialogsState.selectedId = null
  dialogsState.details = null
  dialogsState.draft = []
}

export async function createDialog(question: string): Promise<number | null> {
  dialogsState.busy = true
  try {
    const response = await api.createDialog(question)
    await loadDialogs()
    dialogsState.selectedId = response.dialog_id
    dialogsState.details = null
    dialogsState.draft = []
    await reloadDetails(response.dialog_id)
    notify('Диалог создан, промежуточные ответы готовы к оценке', 'success')
    return response.dialog_id
  } catch (error) {
    notify(errorMessage(error), 'error')
    return null
  } finally {
    dialogsState.busy = false
  }
}

export async function askDialog(question: string): Promise<void> {
  const dialogId = dialogsState.selectedId
  if (dialogId === null) return

  dialogsState.busy = true
  try {
    await api.askDialog(dialogId, question)
    await Promise.all([reloadDetails(dialogId), loadDialogs()])
    notify('Запрос отправлен, промежуточные ответы готовы к оценке', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    dialogsState.busy = false
  }
}

function buildReviewContent(): ReviewContentItem[] {
  const content: ReviewContentItem[] = []

  for (const item of dialogsState.draft) {
    if (item.kind === 'paragraph') {
      const text = item.text.trim()
      if (text) content.push({ text })
      continue
    }

    if (item.mark === 'rejected') continue

    const question = item.question.trim()
    const answer = item.answer.trim()
    if (!answer) {
      throw new Error(`Промежуточный ответ #${item.subans_id}: заполните текст ответа`)
    }
    if (item.mark === 'replaced' && !question) {
      throw new Error(`Промежуточный ответ #${item.subans_id}: для замены нужен и вопрос, и ответ`)
    }

    content.push({
      subans_id: item.subans_id,
      mark: item.mark,
      correct_question: question,
      correct_answer: answer
    })
  }

  if (content.length === 0) {
    throw new Error('Итоговый ответ пуст: добавьте абзац или оставьте хотя бы один промежуточный ответ')
  }
  return content
}

export async function submitReview(): Promise<boolean> {
  const dialogId = dialogsState.selectedId
  if (dialogId === null) return false

  let content: ReviewContentItem[]
  try {
    content = buildReviewContent()
  } catch (error) {
    notify(errorMessage(error), 'error')
    return false
  }

  dialogsState.busy = true
  try {
    await api.reviewDialog(dialogId, { split_complete: true, content })
    await Promise.all([reloadDetails(dialogId), loadDialogs()])
    notify('Ответ сохранён в диалоге', 'success')
    return true
  } catch (error) {
    notify(errorMessage(error), 'error')
    return false
  } finally {
    dialogsState.busy = false
  }
}

export async function resetCurrentDialog(): Promise<void> {
  const dialogId = dialogsState.selectedId
  if (dialogId === null) return

  dialogsState.busy = true
  try {
    await api.resetDialog(dialogId)
    await Promise.all([reloadDetails(dialogId), loadDialogs()])
    notify('Диалог сброшен в состояние ожидания вопросов', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    dialogsState.busy = false
  }
}

export async function deleteDialogById(dialogId: number): Promise<void> {
  dialogsState.busy = true
  try {
    await api.deleteDialog(dialogId)
    if (dialogsState.selectedId === dialogId) clearSelection()
    await loadDialogs()
    notify(`Диалог #${dialogId} удалён`, 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    dialogsState.busy = false
  }
}

export async function regenerateDraftSubanswer(
  subansId: number,
  strategy: RegenerateStrategy
): Promise<void> {
  const item = dialogsState.draft.find(
    (draftItem): draftItem is DraftSubanswer =>
      draftItem.kind === 'subanswer' && draftItem.subans_id === subansId
  )
  if (!item) return

  dialogsState.regeneratingId = subansId
  try {
    const response = await api.regenerateSubanswer(subansId, item.question.trim() || null, strategy)
    item.question = response.question
    item.answer = response.answer
    notify('Ответ перегенерирован', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    dialogsState.regeneratingId = null
  }
}

export function addParagraph(afterUid?: string): void {
  const paragraph: DraftParagraph = { kind: 'paragraph', uid: nextUid(), text: '' }
  const index = afterUid ? dialogsState.draft.findIndex((item) => item.uid === afterUid) : -1
  if (index >= 0) {
    dialogsState.draft.splice(index + 1, 0, paragraph)
  } else {
    dialogsState.draft.push(paragraph)
  }
}

export function removeDraftItem(uid: string): void {
  const index = dialogsState.draft.findIndex((item) => item.uid === uid)
  if (index >= 0) dialogsState.draft.splice(index, 1)
}

export function moveDraftItem(uid: string, offset: number): void {
  const index = dialogsState.draft.findIndex((item) => item.uid === uid)
  if (index < 0) return
  const target = index + offset
  if (target < 0 || target >= dialogsState.draft.length) return
  const [item] = dialogsState.draft.splice(index, 1)
  dialogsState.draft.splice(target, 0, item)
}
