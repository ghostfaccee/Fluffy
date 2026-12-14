import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth'
import { hasRefreshToken } from '@/shared/api/client'

import { landingRoutes } from '@/modules/landing/routes'
import { docsRoutes } from '@/modules/docs/routes'
import { authRoutes } from '@/modules/auth/routes'
import { homeRoutes } from '@/modules/home/routes'
import { chatRoutes } from '@/modules/chat/routes'
import { groupRoutes } from '@/modules/groups/routes'
import { profileRoutes } from '@/modules/profile/routes'
import { friendshipRoutes } from '@/modules/friendships/routes'
import { achievementRoutes } from '@/modules/achievements/routes'
import { settingsRoutes } from '@/modules/settings/routes'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),

  routes: [
    ...landingRoutes,
    ...docsRoutes,
    ...authRoutes,
    ...homeRoutes,
    ...chatRoutes,
    ...groupRoutes,
    ...profileRoutes,
    ...friendshipRoutes,
    ...achievementRoutes,
    ...settingsRoutes,
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  if (!auth.user && hasRefreshToken()) {
    await auth.restoreSession()
  }

  if (to.meta.requiresAuth && !auth.user) {
    return {
      name: 'login',
      query: {
        redirect: to.fullPath,
      },
    }
  }

  if (to.meta.guestOnly && auth.user) {
    return {
      name: 'app',
    }
  }
})

export default router
