import { api } from '@/shared/api/client'

export const achievementsApi = Object.freeze({
  list(userId) {
    const path = userId ? `/achievement/${encodeURIComponent(userId)}` : '/achievement'
    return api(path)
  },

  update() {
    return api('/achievement/update', { method: 'POST' })
  },

  unlockAboveground() {
    return api('/achievement/aboveground', { method: 'POST' })
  },
})
