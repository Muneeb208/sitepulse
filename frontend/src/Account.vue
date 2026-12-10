<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from './api'
import { loadUser, user } from './session'

const { mode } = defineProps({ mode: { type: String, required: true } })
const route = useRoute()
const router = useRouter()
const email = ref('')
const password = ref('')
const current = ref('')
const busy = ref(false)
const error = ref('')
const title = computed(() => ({
  login: 'Sign in',
  register: 'Create an account',
  password: 'Change password',
})[mode])

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    if (mode === 'register') {
      await api('/auth/register', { method: 'POST', body: { email: email.value, password: password.value } })
      await router.replace({ name: 'login', query: { registered: '1' } })
    } else if (mode === 'password') {
      await api('/auth/change-password', {
        method: 'POST',
        body: { current_password: current.value, new_password: password.value },
      })
      user.value = null
      await router.replace({ name: 'login', query: { changed: '1' } })
    } else {
      await api('/auth/login', { method: 'POST', body: { email: email.value, password: password.value } })
      if (!(await loadUser())) throw new Error('The browser session could not be established. Try again.')
      await router.replace({ name: 'websites' })
    }
  } catch (failure) {
    if (mode === 'password' && failure.status === 401) {
      // A wrong current password also returns 401. Confirm whether the session ended.
      try {
        if (!(await loadUser())) {
          await router.replace({ name: 'login', query: { expired: '1' } })
          return
        }
      } catch {
        // Preserve the error from the password request.
      }
    }
    error.value = failure.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="account card" aria-labelledby="account-title">
    <h1 id="account-title">{{ title }}</h1>
    <p v-if="mode === 'login'" class="muted">Access your saved websites.</p>
    <p v-if="route.query.registered === '1'" class="notice" role="status">Account created. Sign in to continue.</p>
    <p v-if="route.query.changed === '1'" class="notice" role="status">Password changed. Sign in with the new password.</p>
    <p v-if="route.query.expired === '1'" class="notice" role="status">Your session ended. Sign in again.</p>
    <p v-if="route.query.unavailable === '1'" class="notice error" role="status">The session check failed. Try signing in again.</p>
    <form @submit.prevent="submit">
      <label v-if="mode !== 'password'">
        Email
        <input v-model.trim="email" type="email" autocomplete="email" maxlength="254" required>
      </label>
      <label v-if="mode === 'password'">
        Current password
        <input v-model="current" type="password" autocomplete="current-password" required>
      </label>
      <label>
        {{ mode === 'password' ? 'New password' : 'Password' }}
        <input
          v-model="password" type="password" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
          :minlength="mode === 'login' ? undefined : 8" required
        >
      </label>
      <p v-if="error" class="notice error" role="alert">{{ error }}</p>
      <button class="primary" :disabled="busy">{{ busy ? 'Please wait…' : title }}</button>
    </form>
    <p v-if="mode === 'login'" class="footer-note">New to SitePulse? <RouterLink to="/register">Create an account</RouterLink></p>
    <p v-if="mode === 'register'" class="footer-note">Already registered? <RouterLink to="/login">Sign in</RouterLink></p>
  </section>
</template>
