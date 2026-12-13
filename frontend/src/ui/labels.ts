import type { DialogState } from '../api/types'

export function dialogStateLabel(state: DialogState): string {
  return state === 'await_asking' ? 'Ожидание вопросов' : 'Ожидание оценки'
}

export function dialogStateClass(state: DialogState): string {
  return state === 'await_asking' ? 'state-await' : 'state-review'
}
