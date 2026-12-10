<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from './api'
import { user } from './session'

const router = useRouter()
const form = reactive({ name: '', url: '', contact_phone: '' })
const websites = ref([])
const pageSize = 25
const offset = ref(0)
const hasMore = ref(false)
const loading = ref(true)
const saving = ref(false)
const listError = ref('')
const saveError = ref('')
const saved = ref('')

async function redirectIfExpired(failure) {
  if (failure.status !== 401) return false
  user.value = null
  await router.replace({ name: 'login', query: { expired: '1' } })
  return true
}

async function load(pageOffset = offset.value) {
  loading.value = true
  listError.value = ''
  try {
    const records = await api('/websites?limit=' + (pageSize + 1) + '&offset=' + pageOffset)
    websites.value = records.slice(0, pageSize)
    hasMore.value = records.length > pageSize
    offset.value = pageOffset
  } catch (failure) {
    if (!(await redirectIfExpired(failure))) listError.value = failure.message
  } finally {
    loading.value = false
  }
}

async function save() {
  if (saving.value) return
  saving.value = true
  saveError.value = ''
  saved.value = ''
  try {
    const website = await api('/websites', {
      method: 'POST',
      body: { name: form.name, url: form.url, contact_phone: form.contact_phone || null },
    })
    saved.value = website.name + ' was saved.'
    Object.assign(form, { name: '', url: '', contact_phone: '' })
    await load()
  } catch (failure) {
    if (!(await redirectIfExpired(failure))) saveError.value = failure.message
  } finally {
    saving.value = false
  }
}

onMounted(() => load())
</script>

<template>
  <section aria-labelledby="websites-title">
    <div class="page-head">
      <div>
        <h1 id="websites-title">Websites</h1>
        <p class="muted">Save the sites you want to keep track of.</p>
      </div>
      <div v-if="user" class="identity">
        <span>{{ user.email }}</span>
        <span class="role">{{ user.role }}</span>
      </div>
    </div>
    <div class="workspace">
      <section class="card" aria-labelledby="add-title">
        <h2 id="add-title">Add website</h2>
        <form @submit.prevent="save">
          <label>Website name <input v-model.trim="form.name" maxlength="100" required></label>
          <label>Website URL <input v-model.trim="form.url" type="url" placeholder="https://example.com" maxlength="2048" required></label>
          <label>Contact phone <span class="muted optional">(optional)</span>
            <input v-model.trim="form.contact_phone" type="tel" minlength="7" maxlength="30" autocomplete="tel">
          </label>
          <p v-if="saveError" class="notice error" role="alert">{{ saveError }}</p>
          <p v-if="saved" class="notice" role="status">{{ saved }}</p>
          <button class="primary" :disabled="saving || loading">{{ saving ? 'Saving…' : 'Save website' }}</button>
        </form>
      </section>
      <section class="card" aria-labelledby="saved-title" :aria-busy="loading">
        <h2 id="saved-title">Saved websites</h2>
        <p v-if="loading" class="muted" role="status">Loading websites…</p>
        <div v-else-if="listError">
          <p class="notice error" role="alert">{{ listError }}</p>
          <button class="secondary" type="button" @click="load()">Retry</button>
        </div>
        <p v-else-if="!websites.length" class="empty">No websites saved yet.</p>
        <template v-else>
          <ul class="record-list">
            <li v-for="website in websites" :key="website.id">
              <strong>{{ website.name }}</strong>
              <span class="record-url">{{ website.url }}</span>
              <small v-if="website.contact_phone">Contact {{ website.contact_phone }}</small>
            </li>
          </ul>
          <div v-if="offset || hasMore" class="pagination">
            <button class="secondary" type="button" :disabled="!offset" @click="load(offset - pageSize)">Previous</button>
            <button class="secondary" type="button" :disabled="!hasMore" @click="load(offset + pageSize)">Next</button>
          </div>
        </template>
      </section>
    </div>
  </section>
</template>
