<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import type { DialogMessage } from '../api/types'

const props = defineProps<{
  messages: DialogMessage[]
}>()

const listElement = ref<HTMLElement | null>(null)

function scrollToBottom(): void {
  void nextTick(() => {
    const element = listElement.value
    if (element) element.scrollTop = element.scrollHeight
  })
}

watch(
  () => props.messages.length,
  () => scrollToBottom()
)

watch(
  () => props.messages.map((message) => message.content).join('\u0000'),
  () => scrollToBottom()
)
</script>

<template>
  <div ref="listElement" class="message-list">
    <p v-if="messages.length === 0" class="messages-empty">
      В диалоге пока нет сообщений. Отправьте первый вопрос.
    </p>

    <div
      v-for="(message, index) in messages"
      :key="index"
      class="message-row"
      :class="message.origin === 'USER' ? 'message-user' : 'message-support'"
    >
      <img
        class="message-avatar"
        :src="message.origin === 'USER' ? '/static/user.png' : '/static/grigory.png'"
        :alt="message.origin === 'USER' ? 'Пользователь' : 'Поддержка'"
      />
      <div class="message-body">
        <div class="message-author">
          {{ message.origin === 'USER' ? 'Пользователь' : 'Григорий' }}
        </div>
        <div class="message-bubble">{{ message.content }}</div>
      </div>
    </div>
  </div>
</template>
