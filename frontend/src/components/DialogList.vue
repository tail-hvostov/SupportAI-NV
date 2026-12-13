<script setup lang="ts">
import { dialogsState, deleteDialogById, loadDialogs, selectDialog } from '../stores/dialogs'
import { dialogStateClass, dialogStateLabel } from '../ui/labels'

const emit = defineEmits<{
  create: []
}>()

async function onDelete(dialogId: number): Promise<void> {
  if (!window.confirm(`Удалить диалог #${dialogId}? Действие необратимо.`)) return
  await deleteDialogById(dialogId)
}
</script>

<template>
  <aside class="dialog-sidebar">
    <div class="sidebar-header">
      <div>
        <h1 class="sidebar-title">Диалоги</h1>
        <p class="sidebar-subtitle">Рабочее место оператора</p>
      </div>
      <button
        class="icon-button"
        type="button"
        title="Обновить список"
        :disabled="dialogsState.listLoading"
        @click="loadDialogs"
      >
        <span :class="{ spinning: dialogsState.listLoading }">⟳</span>
      </button>
    </div>

    <button class="primary-button create-button" type="button" @click="emit('create')">
      <span class="plus">＋</span> Новый диалог
    </button>

    <div class="dialog-list">
      <p v-if="dialogsState.listLoading && dialogsState.dialogs.length === 0" class="list-placeholder">
        Загрузка…
      </p>
      <p v-else-if="dialogsState.dialogs.length === 0" class="list-placeholder">
        Пока нет ни одного диалога. Создайте первый.
      </p>

      <button
        v-for="dialog in dialogsState.dialogs"
        :key="dialog.dialog_id"
        type="button"
        class="dialog-item"
        :class="{ selected: dialog.dialog_id === dialogsState.selectedId }"
        @click="selectDialog(dialog.dialog_id)"
      >
        <span class="dialog-item-main">
          <span class="dialog-id">Диалог #{{ dialog.dialog_id }}</span>
          <span class="state-badge" :class="dialogStateClass(dialog.dialog_state)">
            {{ dialogStateLabel(dialog.dialog_state) }}
          </span>
        </span>
        <span
          class="dialog-remove"
          title="Удалить диалог"
          role="button"
          tabindex="0"
          @click.stop="onDelete(dialog.dialog_id)"
          @keydown.enter.stop="onDelete(dialog.dialog_id)"
        >
          ✕
        </span>
      </button>
    </div>
  </aside>
</template>
