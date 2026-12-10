<script setup>
import { ref } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { api } from './api'
import { user } from './session'

const router = useRouter()
const busy = ref(false)
const error = ref('')
async function logout() {
  busy.value = true
  error.value = ''
  try {
    await api('/auth/logout', { method: 'POST' })
    user.value = null
    await router.replace({ name: 'login' })
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <header class="bar">
    <div class="bar-inner">
      <RouterLink class="brand" to="/" aria-label="SitePulse home">
        <svg width="26" height="26" viewBox="0 0 26 26" fill="none" aria-hidden="true">
          <path d="M2 14h5l3-7 5 13 3-6h6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        SitePulse
      </RouterLink>
      <nav aria-label="Main navigation">
        <template v-if="user">
          <RouterLink to="/websites">Websites</RouterLink>
          <RouterLink to="/password">Change password</RouterLink>
          <button class="link-button" :disabled="busy" @click="logout">Sign out</button>
        </template>
        <template v-else>
          <RouterLink to="/login">Sign in</RouterLink>
          <RouterLink to="/register">Register</RouterLink>
        </template>
      </nav>
    </div>
  </header>
  <main class="shell">
    <p v-if="error" class="notice error" role="alert">{{ error }}</p>
    <RouterView v-slot="{ Component, route }">
      <component :is="Component" :key="route.path" />
    </RouterView>
  </main>
</template>
