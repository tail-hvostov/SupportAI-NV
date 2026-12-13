<script setup lang="ts">
import type { DraftSubanswer, DraftMark } from '../stores/dialogs'

defineProps<{
  item: DraftSubanswer
  index: number
  total: number
  busy: boolean
  regenerating: boolean
}>()

const emit = defineEmits<{
  move: [offset: number]
  regenerate: [strategy: 'fine' | 'sampling']
}>()

const marks: { value: DraftMark; label: string; title: string }[] = [
  { value: 'rejected', label: 'Не нужен', title: 'Не включать этот ответ в итоговый текст' },
  { value: 'confirmed', label: 'Подтверждён', title: 'Ответ в целом устраивает' },
  { value: 'approved', label: 'Одобрен', title: 'Ответ полностью устраивает' },
  { value: 'replaced', label: 'Заменён', title: 'Полностью заменить ответ своим' }
]
</script>

<template>
  <article
    class="review-card subanswer-card"
    :class="{ 'is-rejected': item.mark === 'rejected', 'is-replaced': item.mark === 'replaced' }"
  >
    <header class="review-card-header">
      <div class="review-card-title">
        <span class="review-card-index">{{ index + 1 }}</span>
        <span>Промежуточный ответ #{{ item.subans_id }}</span>
        <span v-if="item.mark === 'rejected'" class="tiny-badge">не войдёт в ответ</span>
        <span v-else-if="item.mark === 'replaced'" class="tiny-badge">замена</span>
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
      </div>
    </header>

    <fieldset class="mark-group" :disabled="busy">
      <legend class="sr-only">Пометка ответа</legend>
      <label
        v-for="mark in marks"
        :key="mark.value"
        class="mark-option"
        :class="{ active: item.mark === mark.value }"
        :title="mark.title"
      >
        <input v-model="item.mark" type="radio" :value="mark.value" />
        <span>{{ mark.label }}</span>
      </label>
    </fieldset>

    <label class="field-label">
      Промежуточный вопрос
      <textarea v-model="item.question" rows="2" class="field" :disabled="busy" />
    </label>

    <label class="field-label">
      Ответ
      <textarea v-model="item.answer" rows="4" class="field" :disabled="busy" />
    </label>

    <p v-if="item.mark === 'replaced'" class="card-hint">
      Для полной замены заполните и вопрос, и ответ — они попадут в базу знаний.
    </p>

    <footer class="review-card-footer">
      <span class="regenerate-label">Перегенерировать:</span>
      <button
        class="ghost-button small"
        type="button"
        :disabled="busy || regenerating"
        @click="emit('regenerate', 'fine')"
      >
        {{ regenerating ? '…' : 'Штрафы' }}
      </button>
      <button
        class="ghost-button small"
        type="button"
        :disabled="busy || regenerating"
        @click="emit('regenerate', 'sampling')"
      >
        {{ regenerating ? '…' : 'Перестановки' }}
      </button>
    </footer>
  </article>
</template>
