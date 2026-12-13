<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { achievementsApi } from '@/modules/achievements/api/achievements'

const props = defineProps({
  profileUserId: {
    type: String,
    default: null,
  },
})

const icons = import.meta.glob('/src/assets/achievements/*.webp', {
  eager: true,
  import: 'default',
  query: '?url',
})

const rarityLabels = {
  rare: 'Редкое',
  epic: 'Эпическое',
  mythic: 'Мифическое',
  legendary: 'Легендарное',
}

const achievements = ref(null)
const pending = ref(false)
const error = ref('')
const status = ref('')
const selected = ref(null)
const dialog = ref(null)
let disposed = false

function iconUrl(achievement) {
  return icons[`/src/assets/achievements/${achievement.icon_key}.webp`]
}

async function loadAchievements(update = false) {
  if (pending.value) return

  pending.value = true
  error.value = ''
  status.value = update ? 'Проверяем достижения…' : 'Загружаем достижения…'

  try {
    const next = await (update ? achievementsApi.update() : achievementsApi.list(props.profileUserId))
    if (disposed) return

    status.value = ''
    if (update) {
      const previousCodes = new Set(achievements.value.map(({ code }) => code))
      status.value = next.some(({ code }) => !previousCodes.has(code))
        ? 'Есть новые достижения!'
        : 'Новых достижений пока нет.'
    }
    achievements.value = next
  } catch (cause) {
    if (disposed) return

    status.value = ''
    if (cause?.status === 429) {
      error.value = 'Слишком много запросов. Попробуйте позже.'
    } else if (cause?.status === 0) {
      error.value = 'Нет связи с сервером.'
    } else {
      error.value = update ? 'Не удалось проверить достижения.' : 'Не удалось загрузить достижения.'
    }
  } finally {
    if (!disposed) pending.value = false
  }
}

async function showAchievement(achievement) {
  selected.value = achievement
  await nextTick()
  dialog.value?.showModal()
}

onMounted(() => loadAchievements())
onBeforeUnmount(() => {
  disposed = true
  dialog.value?.close()
})
</script>

<template>
  <section
    v-if="!profileUserId || achievements === null || achievements.length"
    class="profile-achievements"
    aria-labelledby="profile-achievements-title"
  >
    <header class="profile-achievements__header">
      <h2 id="profile-achievements-title">Достижения</h2>
      <span v-if="achievements?.length" class="profile-achievements__count">
        {{ achievements.length }}
      </span>
    </header>

    <ul v-if="achievements?.length" class="profile-achievements__grid">
      <li v-for="achievement in achievements" :key="achievement.code">
        <button
          class="profile-achievements__badge"
          :data-rarity="achievement.rarity"
          type="button"
          :aria-label="achievement.title"
          :title="achievement.title"
          aria-haspopup="dialog"
          @click="showAchievement(achievement)"
        >
          <img v-if="iconUrl(achievement)" :src="iconUrl(achievement)" alt="" />
          <span v-else aria-hidden="true">★</span>
        </button>
      </li>
    </ul>

    <p v-else-if="achievements && !pending" class="profile-achievements__message">
      Пока нет полученных достижений.
    </p>

    <p v-if="status" class="profile-achievements__message" role="status">{{ status }}</p>
    <p v-if="error" class="form-error" role="alert">{{ error }}</p>

    <button
      v-if="error || (!profileUserId && achievements)"
      class="profile-achievements__action btn btn-secondary btn-small"
      type="button"
      :disabled="pending"
      @click="loadAchievements(achievements !== null)"
    >
      {{ achievements ? 'Проверить новые' : 'Повторить загрузку' }}
    </button>

    <dialog
      ref="dialog"
      class="profile-achievements__dialog"
      aria-labelledby="achievement-title"
      aria-describedby="achievement-description"
      @click.self="dialog.close()"
    >
      <div v-if="selected" class="profile-achievements__details" :data-rarity="selected.rarity">
        <img
          v-if="iconUrl(selected)"
          class="profile-achievements__art"
          :src="iconUrl(selected)"
          alt=""
        />
        <p class="profile-achievements__rarity">
          {{ rarityLabels[selected.rarity] ?? selected.rarity }}
        </p>
        <h2 id="achievement-title">{{ selected.title }}</h2>
        <p id="achievement-description">{{ selected.description }}</p>
        <form method="dialog">
          <button class="btn btn-secondary btn-small" autofocus>Закрыть</button>
        </form>
      </div>
    </dialog>
  </section>
</template>

<style scoped>
.profile-achievements {
  display: grid;
  gap: 12px;
  min-width: 0;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 18px;
  background: var(--bg-card);
  box-shadow: var(--fl-card-shadow);
}

.profile-achievements__header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 4px 8px;
}

.profile-achievements__header h2 {
  margin: 0;
  font-size: 14px;
}

.profile-achievements__count {
  min-width: 24px;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--bg-soft);
  color: var(--muted);
  font-size: 12px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.profile-achievements__grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6px;
  width: min(100%, 162px);
  margin: 0;
  padding: 0;
  list-style: none;
}

[data-rarity='rare'] { --rarity-color: #42c99a; }
[data-rarity='epic'] { --rarity-color: #a06be7; }
[data-rarity='mythic'] { --rarity-color: #e45b8b; }
[data-rarity='legendary'] { --rarity-color: #d89428; }

.profile-achievements__badge {
  position: relative;
  display: grid;
  place-items: center;
  width: 100%;
  aspect-ratio: 1;
  padding: 2px;
  border: 1px solid var(--rarity-color, var(--border));
  border-radius: 10px;
  background: var(--bg-soft);
  color: var(--text);
  cursor: pointer;
}

.profile-achievements__badge:hover {
  box-shadow: 0 0 0 1px var(--rarity-color, var(--border));
}

.profile-achievements__badge:focus-visible {
  outline: 2px solid var(--text);
  outline-offset: 2px;
}

.profile-achievements__badge img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  padding: 2px;
  object-fit: contain;
  border-radius: 7px;
}

.profile-achievements__message {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
}

.profile-achievements__action {
  justify-self: start;
  max-width: 100%;
  min-height: 36px;
  padding-inline: 8px;
  text-align: center;
}

.profile-achievements__dialog {
  width: min(360px, calc(100% - 32px));
  max-height: calc(100% - 32px);
  margin: auto;
  padding: 0;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--bg-card);
  color: var(--text);
}

.profile-achievements__dialog::backdrop {
  background: rgb(0 0 0 / 65%);
}

.profile-achievements__details {
  display: grid;
  justify-items: center;
  gap: 12px;
  padding: 24px;
  text-align: center;
  overflow-wrap: anywhere;
}

.profile-achievements__details h2,
.profile-achievements__details p {
  margin: 0;
}

.profile-achievements__details h2 {
  font-size: 20px;
}

.profile-achievements__art {
  width: 152px;
  max-width: 100%;
  aspect-ratio: 1;
  object-fit: contain;
  border-radius: 12px;
}

.profile-achievements__rarity {
  padding: 3px 10px;
  border: 1px solid var(--rarity-color, var(--border));
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}
</style>
