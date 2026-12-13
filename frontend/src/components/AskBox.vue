<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  busy: boolean
}>()

const emit = defineEmits<{
  submit: [question: string]
}>()

const text = ref('')

function submit(): void {
  const question = text.value.trim()
  if (!question || props.busy) return
  emit('submit', question)
  text.value = ''
}
</script>

<template>
  <form class="ask-box" @submit.prevent="submit">
    <div class="ask-box-header">
      <span class="ask-box-title">Новый вопрос пользователя</span>
      <span class="ask-box-hint">Диалог ожидает вопросов</span>
    </div>
    <div class="ask-box-row">
      <textarea
        v-model="text"
        rows="2"
        placeholder="Введите вопрос пользователя…"
        :disabled="busy"
        @keydown.enter.exact.prevent="submit"
      />
      <button class="primary-button" type="submit" :disabled="busy || !text.trim()">
        {{ busy ? 'Обработка…' : 'Отправить' }}
      </button>
    </div>
    <p class="ask-box-note">
      На каждый вопрос будут сформированы промежуточные ответы для проверки.
    </p>
  </form>
</template>
