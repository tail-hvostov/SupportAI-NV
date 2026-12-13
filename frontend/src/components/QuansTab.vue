<script setup lang="ts">
import { reactive, ref } from 'vue'
import {
  addQuans,
  importQuansFromFile,
  importQuansFromGitlab,
  wipeQuans
} from '../api/client'
import { errorMessage, notify } from '../ui/toast'

interface Pair {
  question: string
  answer: string
}

const pairs = reactive<Pair[]>([{ question: '', answer: '' }])
const addBusy = ref(false)

/**
 * Vue приводит значение <input type="number"> к числу, а пустое поле — к строке.
 * Поэтому порог описан объединённым типом, а разбор всегда идёт через String().
 */
type ThresholdInput = string | number

const gitlab = reactive({
  url: '',
  token: '',
  compression_needed: true,
  compression_threshold: '' as ThresholdInput,
  only_first_quans: true,
  confidential_included: true
})
const gitlabBusy = ref(false)

const fileOptions = reactive({
  compression_needed: true,
  compression_threshold: '' as ThresholdInput,
  only_first_quans: true,
  confidential_included: true
})
const file = ref<File | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const fileBusy = ref(false)

const wipeBusy = ref(false)

function addPair(): void {
  pairs.push({ question: '', answer: '' })
}

function removePair(index: number): void {
  if (pairs.length === 1) {
    pairs[0] = { question: '', answer: '' }
    return
  }
  pairs.splice(index, 1)
}

function parseThreshold(raw: ThresholdInput): number | null | 'invalid' {
  const trimmed = String(raw).trim()
  if (!trimmed) return null
  const value = Number(trimmed)
  if (!Number.isFinite(value) || value <= 0 || value >= 1) return 'invalid'
  return value
}

async function submitPairs(): Promise<void> {
  const filled = pairs.filter((pair) => pair.question.trim() || pair.answer.trim())
  if (filled.length === 0) {
    notify('Добавьте хотя бы одну пару вопрос–ответ', 'error')
    return
  }
  if (filled.some((pair) => !pair.question.trim() || !pair.answer.trim())) {
    notify('В каждой паре должны быть заполнены и вопрос, и ответ', 'error')
    return
  }

  addBusy.value = true
  try {
    await addQuans(
      filled.map((pair) => pair.question.trim()),
      filled.map((pair) => pair.answer.trim())
    )
    pairs.splice(0, pairs.length, { question: '', answer: '' })
    notify('Пары вопрос–ответ добавлены в базу знаний', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    addBusy.value = false
  }
}

async function submitGitlab(): Promise<void> {
  if (!gitlab.url.trim() || !gitlab.token.trim()) {
    notify('Укажите URL и токен GitLab', 'error')
    return
  }
  const threshold = parseThreshold(gitlab.compression_threshold)
  if (threshold === 'invalid') {
    notify('Порог сжатия должен быть в интервале (0, 1)', 'error')
    return
  }

  gitlabBusy.value = true
  try {
    await importQuansFromGitlab({
      url: gitlab.url.trim(),
      token: gitlab.token.trim(),
      compression_needed: gitlab.compression_needed,
      compression_threshold: threshold,
      only_first_quans: gitlab.only_first_quans,
      confidential_included: gitlab.confidential_included
    })
    notify('Импорт из GitLab завершён, база знаний обновлена', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    gitlabBusy.value = false
  }
}

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  file.value = input.files?.[0] ?? null
}

async function submitFile(): Promise<void> {
  if (!file.value) {
    notify('Выберите файл с выгрузкой GitLab', 'error')
    return
  }
  const threshold = parseThreshold(fileOptions.compression_threshold)
  if (threshold === 'invalid') {
    notify('Порог сжатия должен быть в интервале (0, 1)', 'error')
    return
  }

  fileBusy.value = true
  try {
    await importQuansFromFile(file.value, {
      compression_needed: fileOptions.compression_needed,
      compression_threshold: threshold,
      only_first_quans: fileOptions.only_first_quans,
      confidential_included: fileOptions.confidential_included
    })
    file.value = null
    if (fileInput.value) fileInput.value.value = ''
    notify('Файл обработан, база знаний обновлена', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    fileBusy.value = false
  }
}

async function wipe(): Promise<void> {
  if (!window.confirm('Полностью очистить базу знаний Qdrant? Действие необратимо.')) return
  wipeBusy.value = true
  try {
    await wipeQuans()
    notify('База знаний очищена', 'success')
  } catch (error) {
    notify(errorMessage(error), 'error')
  } finally {
    wipeBusy.value = false
  }
}
</script>

<template>
  <section class="quans-tab">
    <header class="page-heading">
      <h2>База знаний</h2>
      <p>Добавление и импорт пар «вопрос–ответ» в Qdrant.</p>
    </header>

    <div class="quans-grid">
      <article class="panel">
        <header class="panel-header">
          <h3>Добавить пары вручную</h3>
          <p>Вопросы и ответы добавляются в базу знаний как есть.</p>
        </header>

        <div class="pairs">
          <div v-for="(pair, index) in pairs" :key="index" class="pair-row">
            <span class="pair-index">{{ index + 1 }}</span>
            <div class="pair-fields">
              <label class="field-label">
                Вопрос
                <textarea v-model="pair.question" rows="2" class="field" :disabled="addBusy" />
              </label>
              <label class="field-label">
                Ответ
                <textarea v-model="pair.answer" rows="3" class="field" :disabled="addBusy" />
              </label>
            </div>
            <button
              class="icon-button danger"
              type="button"
              title="Удалить пару"
              :disabled="addBusy"
              @click="removePair(index)"
            >
              ✕
            </button>
          </div>
        </div>

        <footer class="panel-actions">
          <button class="ghost-button" type="button" :disabled="addBusy" @click="addPair">
            ＋ Ещё пара
          </button>
          <button class="primary-button" type="button" :disabled="addBusy" @click="submitPairs">
            {{ addBusy ? 'Сохранение…' : 'Добавить в базу' }}
          </button>
        </footer>
      </article>

      <article class="panel">
        <header class="panel-header">
          <h3>Импорт из GitLab</h3>
          <p>Прямой разбор обсуждений GitLab. Может занять продолжительное время.</p>
        </header>

        <label class="field-label">
          URL GitLab
          <input v-model="gitlab.url" class="field" type="text" placeholder="https://gitlab.example.com" :disabled="gitlabBusy" />
        </label>
        <label class="field-label">
          Access token
          <input v-model="gitlab.token" class="field" type="password" placeholder="access_token" :disabled="gitlabBusy" />
        </label>
        <label class="field-label">
          Порог сжатия (необязательно, от 0 до 1)
          <input
            v-model="gitlab.compression_threshold"
            class="field"
            type="number"
            min="0"
            max="1"
            step="0.05"
            placeholder="например, 0.5"
            :disabled="gitlabBusy"
          />
        </label>

        <div class="checkbox-group">
          <label class="checkbox-row">
            <input v-model="gitlab.compression_needed" type="checkbox" :disabled="gitlabBusy" />
            <span>Сжимать ответы (compression_needed)</span>
          </label>
          <label class="checkbox-row">
            <input v-model="gitlab.only_first_quans" type="checkbox" :disabled="gitlabBusy" />
            <span>Только первые вопросы (only_first_quans)</span>
          </label>
          <label class="checkbox-row">
            <input v-model="gitlab.confidential_included" type="checkbox" :disabled="gitlabBusy" />
            <span>Включать конфиденциальные сообщения</span>
          </label>
        </div>

        <footer class="panel-actions">
          <button class="primary-button" type="button" :disabled="gitlabBusy" @click="submitGitlab">
            {{ gitlabBusy ? 'Импорт…' : 'Импортировать из GitLab' }}
          </button>
        </footer>
      </article>

      <article class="panel">
        <header class="panel-header">
          <h3>Импорт из файла</h3>
          <p>Загрузите JSON-выгрузку обсуждений GitLab.</p>
        </header>

        <label class="field-label">
          Файл выгрузки
          <input ref="fileInput" class="field" type="file" accept=".json,application/json" :disabled="fileBusy" @change="onFileChange" />
        </label>
        <label class="field-label">
          Порог сжатия (необязательно, от 0 до 1)
          <input
            v-model="fileOptions.compression_threshold"
            class="field"
            type="number"
            min="0"
            max="1"
            step="0.05"
            placeholder="например, 0.5"
            :disabled="fileBusy"
          />
        </label>

        <div class="checkbox-group">
          <label class="checkbox-row">
            <input v-model="fileOptions.compression_needed" type="checkbox" :disabled="fileBusy" />
            <span>Сжимать ответы (compression_needed)</span>
          </label>
          <label class="checkbox-row">
            <input v-model="fileOptions.only_first_quans" type="checkbox" :disabled="fileBusy" />
            <span>Только первые вопросы (only_first_quans)</span>
          </label>
          <label class="checkbox-row">
            <input v-model="fileOptions.confidential_included" type="checkbox" :disabled="fileBusy" />
            <span>Включать конфиденциальные сообщения</span>
          </label>
        </div>

        <footer class="panel-actions">
          <button class="primary-button" type="button" :disabled="fileBusy" @click="submitFile">
            {{ fileBusy ? 'Отправка…' : 'Загрузить файл' }}
          </button>
        </footer>
      </article>

      <article class="panel danger-panel">
        <header class="panel-header">
          <h3>Очистка базы знаний</h3>
          <p>Удаляет все пары «вопрос–ответ» из Qdrant. Действие необратимо.</p>
        </header>
        <footer class="panel-actions">
          <button class="danger-button" type="button" :disabled="wipeBusy" @click="wipe">
            {{ wipeBusy ? 'Очистка…' : 'Очистить базу знаний' }}
          </button>
        </footer>
      </article>
    </div>
  </section>
</template>
