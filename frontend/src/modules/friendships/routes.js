export const friendshipRoutes = [
  {
    path: '/me/friends',
    name: 'my-friends',
    component: () => import('./pages/FriendsView.vue'),
    meta: { requiresAuth: true, title: 'Друзья' },
  },
  {
    path: '/users/:username/friends',
    name: 'user-friends',
    component: () => import('./pages/FriendsView.vue'),
    meta: { requiresAuth: true, title: 'Друзья' },
  },
]
