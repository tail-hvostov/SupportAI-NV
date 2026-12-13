<script setup lang="ts">
import ParagraphCard from './ParagraphCard.vue'
import SubanswerCard from './SubanswerCard.vue'
import {
  addParagraph,
  dialogsState,
  moveDraftItem,
  regenerateDraftSubanswer,
  removeDraftItem,
  submitReview
} from '../stores/dialogs'

async function onRegenerate(subansId: number, strategy: 'fine' | 'sampling'): Promise<void> {
  await regenerateDraftSubanswer(subansId, strategy)
}
</script>

<template>
  <section class="review-editor">
    <header class="review-editor-header">
      <div>
        <h3>Сборка итогового ответа</h3>
        <p>
          Проверьте промежуточные ответы: отредактируйте текст, отметьте каждый ответ
          и расположите блоки в нужном порядке. По умолчанию ответ считается подтверждённым.
        </p>
      </div>
      <span class="counter">{{ dialogsState.draft.length }} блок(ов)</span>
    </header>

    <div class="review-list">
      <p v-if="dialogsState.draft.length === 0" class="review-empty">
        Промежуточных ответов нет. Можно добавить собственный абзац или сбросить диалог.
      </p>

      <template v-for="(item, index) in dialogsState.draft" :key="item.uid">
        <ParagraphCard
          v-if="item.kind === 'paragraph'"
          :item="item"
          :index="index"
          :total="dialogsState.draft.length"
          :busy="dialogsState.busy"
          @move="(offset) => moveDraftItem(item.uid, offset)"
          @remove="removeDraftItem(item.uid)"
        />
        <SubanswerCard
          v-else
          :item="item"
          :index="index"
          :total="dialogsState.draft.length"
          :busy="dialogsState.busy"
          :regenerating="dialogsState.regeneratingId === item.subans_id"
          @move="(offset) => moveDraftItem(item.uid, offset)"
          @regenerate="(strategy) => onRegenerate(item.subans_id, strategy)"
        />
      </template>
    </div>

    <footer class="review-editor-footer">
      <button class="ghost-button" type="button" :disabled="dialogsState.busy" @click="addParagraph()">
        ＋ Добавить свой абзац
      </button>
      <button
        class="primary-button submit-review"
        type="button"
        :disabled="dialogsState.busy"
        @click="submitReview"
      >
        {{ dialogsState.busy ? 'Сохранение…' : 'Завершить оценку' }}
      </button>
    </footer>
  </section>
</template>
