<script setup lang="ts">
import { toasts } from '../ui/toast'
</script>

<template>
  <div class="toast-host" aria-live="polite">
    <TransitionGroup name="toast">
      <div v-for="toast in toasts" :key="toast.id" class="toast" :class="`toast-${toast.kind}`">
        {{ toast.text }}
      </div>
    </TransitionGroup>
  </div>
</template>
