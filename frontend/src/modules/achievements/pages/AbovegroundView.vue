<script setup>
import { onMounted, ref } from 'vue'
import AppShell from '@/app/layouts/AppShell.vue'
import artwork from '@/assets/achievements/aboveground.webp'
import { achievementsApi } from '@/modules/achievements/api/achievements'
import credits from '@/modules/achievements/content/void-credits.txt?raw'

const developerNote = credits.trim()
const status = ref('pending')

async function unlock() {
  status.value = 'pending'
  try {
    await achievementsApi.unlockAboveground()
    status.value = 'unlocked'
  } catch (cause) {
    status.value = cause?.status === 409 ? 'unlocked' : 'error'
  }
}

onMounted(unlock)
</script>

<template>
  <AppShell>
    <section class="app-section aboveground" aria-label="Тайная страница">
      <img :src="artwork" alt="" width="144" height="144" />
      <h2>Ты нашёл тайную страницу!</h2>
      <p v-if="status === 'pending'" role="status">Сохраняем достижение…</p>
      <p v-else-if="status === 'unlocked'" role="status">Достижение «Надполье» в твоём профиле.</p>
      <template v-else>
        <p class="form-error" role="alert">Не удалось сохранить достижение.</p>
        <button class="btn btn-secondary btn-small" type="button" @click="unlock">Повторить</button>
      </template>
      <RouterLink :to="{ name: 'me' }" class="btn btn-secondary btn-small">← В свой профиль</RouterLink>

      <footer v-if="developerNote" class="aboveground__credits">
        <h3>От разработчика</h3>
        <p>{{ developerNote }}</p>
      </footer>
    </section>
  </AppShell>
</template>

<style scoped>
.aboveground {
  display: grid;
  justify-items: center;
  gap: 12px;
  padding: 24px;
  border: 1px solid var(--border);
  background: var(--bg-card);
  text-align: center;
}

.aboveground img {
  max-width: 100%;
  height: auto;
  border-radius: 14px;
}

.aboveground__credits {
  justify-self: center;
  width: min(100%, 32rem);
  margin-top: 12px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  color: var(--muted);
  text-align: start;
}

.aboveground__credits h3 {
  margin: 0 0 8px;
  font-size: 14px;
}

.aboveground__credits p {
  margin: 0;
  font-size: 14px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
