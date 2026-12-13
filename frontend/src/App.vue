<script setup lang="ts">
import { onMounted, ref } from 'vue'
import DialogList from './components/DialogList.vue'
import DialogView from './components/DialogView.vue'
import NewDialogModal from './components/NewDialogModal.vue'
import QuansTab from './components/QuansTab.vue'
import ToastHost from './components/ToastHost.vue'
import { createDialog, dialogsState, loadDialogs } from './stores/dialogs'

type Tab = 'dialogs' | 'quans'

const tab = ref<Tab>('dialogs')
const createOpen = ref(false)
const creating = ref(false)

onMounted(() => {
  void loadDialogs()
})

async function handleCreate(question: string): Promise<void> {
  creating.value = true
  const dialogId = await createDialog(question)
  creating.value = false
  if (dialogId !== null) createOpen.value = false
}
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand">
        <span class="brand-mark">S</span>
        <div>
          <div class="brand-name">SupportAI</div>
          <div class="brand-sub">Рабочее место оператора</div>
        </div>
      </div>

      <nav class="top-tabs" aria-label="Разделы">
        <button
          type="button"
          class="top-tab"
          :class="{ active: tab === 'dialogs' }"
          @click="tab = 'dialogs'"
        >
          Диалоги
        </button>
        <button
          type="button"
          class="top-tab"
          :class="{ active: tab === 'quans' }"
          @click="tab = 'quans'"
        >
          База знаний
        </button>
      </nav>
    </header>

    <main class="app-main">
      <div v-if="tab === 'dialogs'" class="dialogs-layout">
        <DialogList @create="createOpen = true" />

        <DialogView v-if="dialogsState.selectedId !== null" />

        <section v-else class="empty-workspace">
          <div class="empty-workspace-mark">💬</div>
          <h2>Выберите диалог</h2>
          <p>
            Слева находится список диалогов с их текущим состоянием. Откройте существующий
            диалог или создайте новый, чтобы отправить вопрос пользователя.
          </p>
        </section>
      </div>

      <QuansTab v-else />
    </main>

    <NewDialogModal
      v-if="createOpen"
      :creating="creating"
      @close="createOpen = false"
      @create="handleCreate"
    />

    <ToastHost />
  </div>
</template>
