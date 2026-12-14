<script setup lang="ts">
import { computed } from 'vue'
import AskBox from './AskBox.vue'
import MessageList from './MessageList.vue'
import ReviewEditor from './ReviewEditor.vue'
import {
  askDialog,
  deleteDialogById,
  dialogsState,
  resetCurrentDialog
} from '../stores/dialogs'
import { dialogStateClass, dialogStateLabel } from '../ui/labels'

const details = computed(() => dialogsState.details)
const messages = computed(() => details.value?.messages ?? [])

async function onAsk(question: string): Promise<void> {
  await askDialog(question)
}

async function onReset(): Promise<void> {
  if (!details.value) return
  const dialogId = details.value.dialog_id
  if (
    !window.confirm(
      `Сбросить диалог #${dialogId}? Промежуточные ответы и сообщения последнего запроса будут удалены.`
    )
  ) {
    return
  }
  await resetCurrentDialog()
}

async function onDelete(): Promise<void> {
  if (!details.value) return
  const dialogId = details.value.dialog_id
  if (!window.confirm(`Удалить диалог #${dialogId}? Действие необратимо.`)) return
  await deleteDialogById(dialogId)
}
</script>

<template>
  <section class="dialog-view">
    <div v-if="dialogsState.detailsLoading && !details" class="dialog-placeholder">
      <span class="spinner" /> Загрузка диалога…
    </div>

    <template v-else-if="details">
      <header class="dialog-view-header">
        <div class="dialog-heading">
          <h2>Диалог #{{ details.dialog_id }}</h2>
          <span class="state-badge" :class="dialogStateClass(details.dialog_state)">
            {{ dialogStateLabel(details.dialog_state) }}
          </span>
          <span v-if="dialogsState.detailsLoading" class="refreshing">обновление…</span>
        </div>
        <div class="dialog-view-actions">
          <button class="ghost-button" type="button" :disabled="dialogsState.busy" @click="onReset">
            Сбросить
          </button>
          <button class="ghost-button danger" type="button" :disabled="dialogsState.busy" @click="onDelete">
            Удалить
          </button>
        </div>
      </header>

      <div class="dialog-body">
        <MessageList :messages="messages" :review-mode="details.dialog_state === 'subanswer_review'" />

        <ReviewEditor v-if="details.dialog_state === 'subanswer_review'" />
        <AskBox v-else :busy="dialogsState.busy" @submit="onAsk" />
      </div>
    </template>

    <div v-else class="dialog-placeholder">
      Диалог не выбран.
    </div>
  </section>
</template>
