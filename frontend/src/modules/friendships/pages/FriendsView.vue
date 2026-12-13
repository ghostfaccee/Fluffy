<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AppShell from '@/app/layouts/AppShell.vue'
import { useAuthStore } from '@/modules/auth/stores/auth'
import { friendshipErrorMessage } from '@/modules/friendships/api/friendships'
import FriendshipList from '@/modules/friendships/components/FriendshipList.vue'

const route = useRoute()
const auth = useAuthStore()
const username = computed(() => route.params.username)
const currentUserId = computed(() => auth.user?.user_id)
const owner = ref(null)
const error = ref('')
const retry = ref(0)
const backTo = computed(() => username.value && username.value !== auth.user?.username
  ? { name: 'user', params: { username: username.value } }
  : { name: 'me' })

watch([username, currentUserId, retry], async ([name, userId], _, onCleanup) => {
  owner.value = null
  error.value = ''
  if (!userId) return

  if (!name || name === auth.user.username) {
    owner.value = auth.user
    return
  }

  let active = true
  onCleanup(() => { active = false })

  try {
    const profile = await auth.fetchUserByUsername(name)
    if (active) owner.value = profile
  } catch (cause) {
    if (active) {
      error.value = cause?.status === 404
        ? 'Пользователь не найден.'
        : friendshipErrorMessage(cause, 'Не удалось загрузить профиль.')
    }
  }
}, { immediate: true })
</script>

<template>
  <AppShell>
    <section class="app-section friends-page">
      <RouterLink :to="backTo" class="btn btn-secondary btn-small">← К профилю</RouterLink>

      <FriendshipList
        v-if="owner && currentUserId"
        :key="`${currentUserId}:${owner.user_id}`"
        kind="accepted"
        :current-user-id="currentUserId"
        :profile-user-id="owner.user_id === currentUserId ? null : owner.user_id"
        standalone
      />
      <div v-else-if="error" role="alert">
        <p class="form-error">{{ error }}</p>
        <button class="btn btn-secondary btn-small" type="button" @click="retry++">Повторить</button>
      </div>
      <p v-else class="app-hint" role="status">Загружаем профиль…</p>
    </section>
  </AppShell>
</template>

<style scoped>
.friends-page {
  display: grid;
  justify-items: start;
  gap: 16px;
}
</style>
