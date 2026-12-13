export const achievementRoutes = [
  {
    path: '/void',
    name: 'void',
    component: () => import('./pages/AbovegroundView.vue'),
    meta: { requiresAuth: true, title: 'Секретная страница! (＾▽＾)' },
  },
]
