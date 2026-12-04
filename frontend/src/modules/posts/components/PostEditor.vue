<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import PostMedia from './PostMedia.vue'
import {
  POST_MEDIA_ACCEPT,
  POST_MEDIA_LIMIT,
  postsApi,
  validatePostMedia,
} from '../api/posts'

const props = defineProps({
  post: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['saved', 'cancel'])

const form = reactive({ title: '', content: '' })
const initial = reactive({ title: '', content: '', attachmentIds: [] })

const titleInput = ref(null)
const picker = ref(null)
const phase = ref('idle')
const error = ref('')
const fileError = ref('')
const attachments = ref([])
const uncertainResult = ref(false)

let submission = null
let replacementTarget = null

const editing = computed(() => Boolean(props.post?.post_id))
const pending = computed(() => phase.value !== 'idle')
const locked = computed(() => pending.value || uncertainResult.value)
const activeAttachments = computed(() => attachments.value.filter((item) => !item.removed))
const removedAttachments = computed(() => attachments.value.filter((item) => item.removed))
const freeSlots = computed(() => POST_MEDIA_LIMIT - activeAttachments.value.length)
const attachmentsChanged = computed(
  () =>
    activeAttachments.value.length !== initial.attachmentIds.length ||
    activeAttachments.value.some(
      (item, index) => item.file || item.attachment?.attachment_id !== initial.attachmentIds[index],
    ),
)

const dirty = computed(
  () =>
    form.title !== initial.title ||
    form.content !== initial.content ||
    attachmentsChanged.value,
)

const valid = computed(
  () =>
    form.title.trim().length > 0 &&
    form.title.length <= 200 &&
    form.content.trim().length > 0 &&
    form.content.length <= 4096,
)

const submitLabel = computed(() => {
  if (phase.value === 'uploading') return 'Загружаем вложения…'
  if (phase.value === 'saving') {
    return editing.value ? 'Сохраняем…' : 'Публикуем…'
  }
  return editing.value ? 'Сохранить' : 'Опубликовать'
})

function resetDraft(post) {
  for (const item of attachments.value) {
    if (item.previewUrl) URL.revokeObjectURL(item.previewUrl)
  }
  attachments.value = (post?.post_attachments ?? []).map((attachment) => ({
    id: attachment.attachment_id,
    attachment,
    removed: false,
  }))
  replacementTarget = null
  fileError.value = ''

  form.title = post?.title ?? ''
  form.content = post?.content ?? ''
  initial.title = form.title
  initial.content = form.content
  initial.attachmentIds = attachments.value.map(({ attachment }) => attachment.attachment_id)
}

function openPicker(item = null) {
  if (locked.value || (!item && freeSlots.value <= 0)) return

  replacementTarget = item
  picker.value.multiple = !item
  picker.value.click()
}

function onFileChange(event) {
  const files = Array.from(event.target.files ?? [])
  const target = replacementTarget
  replacementTarget = null
  event.target.value = ''

  if (!files.length || locked.value) return
  if (target && !activeAttachments.value.includes(target)) return

  const limit = target ? 1 : freeSlots.value
  if (files.length > limit) {
    fileError.value = target
      ? 'Для замены выберите один файл.'
      : `Свободных мест: ${limit}. Выберите меньше файлов.`
    return
  }

  let types
  try {
    types = files.map(validatePostMedia)
  } catch (cause) {
    fileError.value = cause.message
    return
  }

  const previews = files.map((file, index) => ({
    file,
    previewUrl: URL.createObjectURL(file),
    isVideo: types[index].startsWith('video/'),
    uploadedKey: null,
  }))

  if (target) {
    if (target.previewUrl) URL.revokeObjectURL(target.previewUrl)
    Object.assign(target, previews[0])
  } else {
    attachments.value.push(...previews.map((preview) => ({ id: preview.previewUrl, ...preview })))
  }

  fileError.value = ''
  error.value = ''
}

function removeAttachment(item) {
  if (locked.value) return
  if (item.previewUrl) discardPreview(item)

  if (item.attachment) {
    item.removed = true
  } else {
    attachments.value = attachments.value.filter((entry) => entry !== item)
  }
  fileError.value = ''
  error.value = ''
}

function discardPreview(item) {
  URL.revokeObjectURL(item.previewUrl)
  item.previewUrl = ''
  item.file = null
  item.uploadedKey = null
}

function undoReplacement(item) {
  if (locked.value) return

  discardPreview(item)
  fileError.value = ''
  error.value = ''
}

function undoRemoval(item) {
  if (locked.value || freeSlots.value <= 0) return

  item.removed = false
  fileError.value = ''
  error.value = ''
}

function moveAttachment(index, direction, event) {
  if (locked.value) return

  const item = activeAttachments.value[index]
  const neighbor = activeAttachments.value[index + direction]
  if (!neighbor) return

  const itemIndex = attachments.value.indexOf(item)
  const neighborIndex = attachments.value.indexOf(neighbor)
  const reordered = [...attachments.value]
  reordered[itemIndex] = neighbor
  reordered[neighborIndex] = item
  attachments.value = reordered
  error.value = ''

  const button = event.currentTarget
  if (document.activeElement === button) nextTick(() => button.focus())
}

watch(
  () => props.post,
  (post) => {
    submission?.abort()
    submission = null
    phase.value = 'idle'
    error.value = ''
    uncertainResult.value = false
    resetDraft(post)
  },
  { immediate: true },
)

function errorMessage(cause) {
  if (cause?.status === 429) {
    return 'Слишком много запросов. Подождите немного перед повторной отправкой.'
  }

  if (cause?.status === 403) {
    return 'Недостаточно прав для этого действия.'
  }

  if (cause?.status === 404) {
    return 'Публикация не найдена. Возможно, она уже удалена.'
  }

  if (Array.isArray(cause?.detail)) {
    return (
      cause.detail.map((item) => item.msg).filter(Boolean).join('. ') ||
      'Проверьте заполненные поля.'
    )
  }

  return typeof cause?.detail === 'string'
    ? cause.detail
    : cause?.message || 'Не удалось сохранить публикацию.'
}

async function submit() {
  if (locked.value || !valid.value) return
  if (editing.value && !dirty.value) return

  const postId = props.post?.post_id
  const updateAttachments = !postId || attachmentsChanged.value
  const items = activeAttachments.value
  if (updateAttachments && items.some((item) => !item.file && !item.attachment?.media_key)) {
    error.value =
      'Сервер не передал ключи некоторых вложений. ' +
      'Обновите страницу или уберите недоступные вложения перед сохранением.'
    return
  }

  const controller = new AbortController()
  const { signal } = controller
  const data = { title: form.title, content: form.content }

  submission = controller
  error.value = ''

  try {
    if (updateAttachments) {
      for (const item of items) {
        if (item.file && !item.uploadedKey) {
          phase.value = 'uploading'
          const key = await postsApi.uploadMedia(item.file, { signal })
          if (signal.aborted) return
          item.uploadedKey = key
        }
      }

      data.mediaKeys = items.map((item) => item.file ? item.uploadedKey : item.attachment.media_key)
    }

    if (signal.aborted) return

    phase.value = 'saving'

    const saved = postId
      ? await postsApi.update(postId, data)
      : await postsApi.create(data)

    if (signal.aborted) return

    resetDraft(postId ? saved : null)

    emit('saved', saved)
  } catch (cause) {
    if (signal.aborted) return

    if (
      phase.value === 'saving' &&
      (cause?.status === 0 ||
        cause?.status >= 500 ||
        cause instanceof TypeError ||
        cause instanceof SyntaxError)
    ) {
      uncertainResult.value = true
      error.value =
        'Не удалось подтвердить сохранение. Сервер мог уже принять изменения. ' +
        'Закройте редактор и обновите страницу, чтобы проверить публикацию.'
    } else {
      error.value = errorMessage(cause)
    }
  } finally {
    if (submission === controller) {
      submission = null
      phase.value = 'idle'
    }
  }
}

function cancel() {
  if (pending.value) return
  if (dirty.value && !window.confirm('Отменить несохранённые изменения?')) return
  emit('cancel')
}

function beforeUnload(event) {
  if (!dirty.value && !pending.value) return

  event.preventDefault()
  event.returnValue = ''
}

window.addEventListener('beforeunload', beforeUnload)

onMounted(() => {
  const input = titleInput.value
  input.focus({ preventScroll: true })
  // Прокручиваем после вставки редактора, чтобы браузер не удерживал старую позицию списка.
  requestAnimationFrame(() => {
    if (document.activeElement === input) input.scrollIntoView({ block: 'center' })
  })
})

onBeforeUnmount(() => {
  submission?.abort()
  resetDraft(null)
  window.removeEventListener('beforeunload', beforeUnload)
})
</script>

<template>
  <form class="post-editor" :aria-busy="pending" @submit.prevent="submit">
    <header class="post-editor__header">
      <div>
        <h2>{{ editing ? 'Редактирование публикации' : 'Новая публикация' }}</h2>
        <p>Поделитесь тем, что для вас важно.</p>
      </div>
      <span class="post-editor__badge">Публикация</span>
    </header>

    <fieldset :disabled="locked">
      <label class="post-editor__field">
        <span>Заголовок</span>
        <input
          ref="titleInput"
          v-model="form.title"
          name="title"
          type="text"
          maxlength="200"
          placeholder="О чём хотите рассказать?"
          required
        />
        <small>{{ form.title.length }} / 200</small>
      </label>

      <label class="post-editor__field">
        <span>Текст публикации</span>
        <textarea
          v-model="form.content"
          name="content"
          maxlength="4096"
          placeholder="Ваши мысли, новости или небольшая история…"
          rows="7"
          required
        />
        <small>{{ form.content.length }} / 4096</small>
      </label>

      <div class="post-editor__attachment">
        <p class="post-editor__attachment-label">
          Вложения
          <span class="post-editor__hint">
            · {{ activeAttachments.length }} / {{ POST_MEDIA_LIMIT }}
          </span>
        </p>

        <input
          ref="picker"
          type="file"
          name="media"
          :accept="POST_MEDIA_ACCEPT"
          multiple
          hidden
          @change="onFileChange"
        />

        <ol
          v-if="activeAttachments.length"
          class="post-editor__attachments"
          role="list"
          aria-label="Порядок вложений"
        >
          <li
            v-for="(item, index) in activeAttachments"
            :key="item.id"
          >
            <div class="post-editor__media-frame">
              <PostMedia
                v-if="!item.file"
                class="post-editor__published-media"
                :post="post"
                :attachment="item.attachment"
                :position="index"
              />

              <video
                v-else-if="item.isVideo"
                class="post-editor__preview post-editor__preview--video"
                :src="item.previewUrl"
                controls
                playsinline
                preload="metadata"
                :aria-label="`Предпросмотр видео: ${item.file.name}`"
              />

              <img
                v-else
                class="post-editor__preview"
                :src="item.previewUrl"
                :alt="`Предпросмотр изображения: ${item.file.name}`"
              />

              <button
                class="post-editor__remove"
                type="button"
                :aria-label="item.attachment
                  ? `Удалить вложение ${index + 1}`
                  : `Убрать файл ${item.file.name}`"
                title="Убрать вложение"
                @click="removeAttachment(item)"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path
                    d="m6 6 12 12M18 6 6 18"
                    stroke="currentColor"
                    stroke-width="2"
                    stroke-linecap="round"
                  />
                </svg>
              </button>
            </div>

            <p v-if="item.file" class="post-editor__file-name">{{ item.file.name }}</p>

            <div class="post-editor__attachment-actions">
              <button
                class="post-editor__button post-editor__button--secondary"
                type="button"
                :aria-label="`Заменить вложение ${index + 1}`"
                @click="openPicker(item)"
              >
                Заменить
              </button>
              <button
                v-if="item.attachment && item.file"
                class="post-editor__button post-editor__button--secondary"
                type="button"
                :aria-label="`Отменить замену вложения ${index + 1}`"
                @click="undoReplacement(item)"
              >
                Отменить замену
              </button>
            </div>

            <div v-if="activeAttachments.length > 1" class="post-editor__attachment-actions">
              <span class="post-editor__position">{{ index + 1 }} / {{ activeAttachments.length }}</span>
              <button
                class="post-editor__button post-editor__button--secondary"
                type="button"
                :aria-disabled="index === 0"
                :aria-label="`Переместить вложение ${index + 1} раньше`"
                @click="moveAttachment(index, -1, $event)"
              >
                Раньше
              </button>
              <button
                class="post-editor__button post-editor__button--secondary"
                type="button"
                :aria-disabled="index === activeAttachments.length - 1"
                :aria-label="`Переместить вложение ${index + 1} позже`"
                @click="moveAttachment(index, 1, $event)"
              >
                Позже
              </button>
            </div>
          </li>
        </ol>

        <template v-if="removedAttachments.length">
          <div
            v-for="item in removedAttachments"
            :key="item.attachment.attachment_id"
            class="post-editor__removal"
          >
            <p role="status">
              Исходное вложение {{ item.attachment.position + 1 }} будет удалено после сохранения.
            </p>
            <button
              class="post-editor__button post-editor__button--secondary"
              type="button"
              :disabled="freeSlots <= 0"
              :aria-label="`Отменить удаление исходного вложения ${item.attachment.position + 1}`"
              @click="undoRemoval(item)"
            >
              Отменить удаление
            </button>
          </div>
          <p v-if="freeSlots <= 0" class="post-editor__hint post-editor__undo-hint">
            Чтобы восстановить файл, освободите место.
          </p>
        </template>

        <button
          v-if="freeSlots > 0"
          class="post-editor__picker"
          type="button"
          @click="openPicker()"
        >
          <span class="post-editor__picker-icon" aria-hidden="true">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
              <rect
                x="3"
                y="4"
                width="18"
                height="16"
                rx="3"
                stroke="currentColor"
                stroke-width="1.7"
              />
              <circle cx="8.5" cy="9" r="1.4" fill="currentColor" />
              <path
                d="m4 17 4-4 3 3 4.5-5 4.5 5"
                stroke="currentColor"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </span>

          <span class="post-editor__picker-copy">
            <strong>Добавить фото или видео</strong>
            <span>JPEG, PNG, MP4 или MPEG · свободных мест: {{ freeSlots }}</span>
          </span>

          <svg
            class="post-editor__picker-plus"
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M12 5v14M5 12h14"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
            />
          </svg>
        </button>

        <p v-if="fileError" class="post-editor__error" role="alert">
          {{ fileError }}
        </p>
      </div>
    </fieldset>

    <p v-if="error" class="post-editor__error" role="alert">
      {{ error }}
    </p>

    <footer class="post-editor__footer">
      <button
        class="post-editor__button post-editor__button--secondary"
        type="button"
        :disabled="pending"
        @click="cancel"
      >
        Отмена
      </button>

      <button
        class="post-editor__button post-editor__button--primary"
        type="submit"
        :disabled="locked || !valid || (editing && !dirty)"
      >
        {{ submitLabel }}
      </button>
    </footer>
  </form>
</template>

<style scoped>
.post-editor {
  color: inherit;
  font: inherit;
}

.post-editor__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 24px;
}

.post-editor__header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 650;
  letter-spacing: -0.025em;
}

.post-editor__header p {
  margin: 7px 0 0;
  color: var(--muted);
  font-size: 14px;
}

.post-editor__badge {
  padding: 6px 10px;
  border-radius: 999px;
  background: color-mix(in srgb, currentColor 6%, transparent);
  font-size: 12px;
}

.post-editor fieldset {
  display: grid;
  gap: 20px;
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.post-editor__field {
  display: grid;
  gap: 8px;
  font-size: 14px;
  font-weight: 500;
}

.post-editor__field input,
.post-editor__field textarea {
  box-sizing: border-box;
  width: 100%;
  min-width: 0;
  padding: 13px 15px;
  border: 1px solid color-mix(in srgb, currentColor 16%, transparent);
  border-radius: 12px;
  background: color-mix(in srgb, currentColor 3%, transparent);
  color: inherit;
  font: inherit;
  line-height: 1.6;
}

.post-editor__field textarea {
  min-height: 180px;
  resize: vertical;
}

.post-editor__field input::placeholder,
.post-editor__field textarea::placeholder {
  color: inherit;
  opacity: 0.45;
}

.post-editor :is(input, textarea, button):focus-visible {
  outline: 2px solid var(--accent, var(--fluffy-accent, currentColor));
  outline-offset: 3px;
}

.post-editor__field small {
  justify-self: end;
  color: var(--muted);
  font-size: 12px;
  font-weight: 400;
}

.post-editor__attachment {
  display: grid;
  gap: 10px;
  min-width: 0;
}

.post-editor__attachment-label {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.post-editor__hint {
  color: var(--muted);
  font-size: 12px;
  font-weight: 400;
}

.post-editor__picker {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  min-width: 0;
  padding: 12px;
  border: 1px dashed var(--border);
  border-radius: 12px;
  background: color-mix(in srgb, currentColor 3%, transparent);
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.post-editor__picker:hover:not(:disabled) {
  border-color: var(--accent, var(--fluffy-accent, currentColor));
}

.post-editor__picker-icon {
  display: grid;
  flex: 0 0 40px;
  height: 40px;
  place-items: center;
  border-radius: 10px;
  background: color-mix(
    in srgb,
    var(--accent, var(--fluffy-accent, currentColor)) 14%,
    transparent
  );
  color: var(--accent, var(--fluffy-accent, currentColor));
}

.post-editor__picker-copy {
  display: grid;
  flex: 1 1 auto;
  gap: 3px;
  min-width: 0;
  overflow-wrap: anywhere;
}

.post-editor__picker-copy strong {
  font-size: 14px;
  font-weight: 600;
}

.post-editor__picker-copy > span {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.4;
}

.post-editor__picker-plus {
  flex: 0 0 auto;
  color: var(--muted);
}

.post-editor__attachments {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr));
  align-items: start;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.post-editor__attachment-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
  color: var(--muted);
  font-size: 12px;
}

.post-editor__position {
  margin-right: auto;
}

.post-editor__attachment-actions .post-editor__button {
  padding-inline: 10px;
}

.post-editor__media-frame {
  position: relative;
  min-width: 0;
}

.post-editor__published-media {
  --post-media-width: 100%;
  --post-media-image-height: min(280px, 42vh);
  --post-media-video-height: min(280px, 42vh);
}

.post-editor__preview {
  display: block;
  box-sizing: border-box;
  width: 100%;
  height: auto;
  max-height: min(280px, 42vh);
  border: 1px solid var(--border);
  border-radius: 12px;
  background: color-mix(in srgb, currentColor 5%, transparent);
  object-fit: contain;
}

.post-editor__preview--video {
  aspect-ratio: 16 / 9;
  background: #111318;
}

.post-editor__remove {
  position: absolute;
  z-index: 1;
  top: 8px;
  right: 8px;
  display: grid;
  width: 44px;
  height: 44px;
  padding: 0;
  place-items: center;
  border: 1px solid rgb(255 255 255 / 25%);
  border-radius: 50%;
  background: rgb(0 0 0 / 75%);
  color: #fff;
  cursor: pointer;
}

.post-editor__remove:hover:not(:disabled) {
  background: #942e3b;
}

.post-editor__removal {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: 12px;
}

.post-editor__removal p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.5;
}

.post-editor__undo-hint {
  margin: 0;
}

.post-editor__file-name {
  margin: 6px 0 0;
  color: var(--muted);
  font-size: 13px;
  overflow-wrap: anywhere;
}

.post-editor__error {
  margin: 10px 0 0;
  padding: 12px 14px;
  border: 1px solid currentColor;
  border-radius: 10px;
  font-size: 14px;
  line-height: 1.5;
}

.post-editor__footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
}

.post-editor__button {
  min-height: 42px;
  padding: 10px 14px;
  border: 1px solid transparent;
  border-radius: 10px;
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.post-editor__button--primary {
  background: var(--fluffy-accent, CanvasText);
  color: var(--fluffy-on-accent, Canvas);
}

.post-editor__button--secondary {
  background: color-mix(in srgb, currentColor 6%, transparent);
  color: inherit;
}

.post-editor button:is(:disabled, [aria-disabled='true']) {
  opacity: 0.45;
  cursor: not-allowed;
}

@media (max-width: 480px) {
  .post-editor__badge,
  .post-editor__picker-plus {
    display: none;
  }

  .post-editor__footer {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }
}
</style>
