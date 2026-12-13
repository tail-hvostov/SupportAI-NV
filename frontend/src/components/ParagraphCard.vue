<script setup lang="ts">
import type { DraftParagraph } from '../stores/dialogs'

defineProps<{
  item: DraftParagraph
  index: number
  total: number
  busy: boolean
}>()

const emit = defineEmits<{
  move: [offset: number]
  remove: []
}>()
</script>

<template>
  <article class="review-card paragraph-card">
    <header class="review-card-header">
      <div class="review-card-title">
        <span class="review-card-index">{{ index + 1 }}</span>
        <span>Свой абзац</span>
        <span class="tiny-badge">дополнительный текст</span>
      </div>
      <div class="reorder-buttons">
        <button
          class="icon-button"
          type="button"
          title="Выше"
          :disabled="index === 0 || busy"
          @click="emit('move', -1)"
        >
          ↑
        </button>
        <button
          class="icon-button"
          type="button"
          title="Ниже"
          :disabled="index === total - 1 || busy"
          @click="emit('move', 1)"
        >
          ↓
        </button>
        <button class="icon-button danger" type="button" title="Удалить абзац" :disabled="busy" @click="emit('remove')">
          ✕
        </button>
      </div>
    </header>

    <label class="field-label">
      Текст абзаца
      <textarea
        v-model="item.text"
        rows="4"
        class="field"
        :disabled="busy"
        placeholder="Введите собственный абзац итогового ответа…"
      />
    </label>
  </article>
</template>
