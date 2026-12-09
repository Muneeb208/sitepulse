import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Account from './Account.vue'
import Websites from './Websites.vue'
import { loadUser } from './session'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/websites' },
    { path: '/login', name: 'login', component: Account, props: { mode: 'login' } },
    { path: '/register', name: 'register', component: Account, props: { mode: 'register' } },
    { path: '/password', name: 'password', component: Account, props: { mode: 'password' }, meta: { private: true } },
    { path: '/websites', name: 'websites', component: Websites, meta: { private: true } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  if (!to.meta.private) return
  try {
    if (await loadUser()) return
    return { name: 'login' }
  } catch {
    return { name: 'login', query: { unavailable: '1' } }
  }
})

createApp(App).use(router).mount('#app')
