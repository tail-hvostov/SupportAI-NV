<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  creating: boolean
}>()

const emit = defineEmits<{
  close: []
  create: [question: string]
}>()

const question = ref('')

function submit(): void {
  const value = question.value.trim()
  if (!value || props.creating) return
  emit('create', value)
}
</script>

<template>
  <div class="modal-backdrop" @click.self="!creating && emit('close')">
    <div class="modal" role="dialog" aria-modal="true" aria-labelledby="new-dialog-title">
      <header class="modal-header">
        <h2 id="new-dialog-title">Новый диалог</h2>
        <button class="icon-button" type="button" :disabled="creating" @click="emit('close')">✕</button>
      </header>

      <p class="modal-description">
        Введите первый вопрос пользователя. Сервер разобьёт его на промежуточные запросы,
        сформирует ответы и сразу переведёт диалог в состояние оценки.
      </p>

      <label class="field-label" for="new-dialog-question">Вопрос пользователя</label>
      <textarea
        id="new-dialog-question"
        v-model="question"
        rows="4"
        class="field"
        placeholder="Например: как восстановить доступ к личному кабинету?"
        :disabled="creating"
        autofocus
        @keydown.enter.exact.prevent="submit"
      />

      <footer class="modal-actions">
        <button class="ghost-button" type="button" :disabled="creating" @click="emit('close')">
          Отмена
        </button>
        <button
          class="primary-button"
          type="button"
          :disabled="creating || !question.trim()"
          @click="submit"
        >
          {{ creating ? 'Создание…' : 'Создать диалог' }}
        </button>
      </footer>
    </div>
  </div>
</template>
