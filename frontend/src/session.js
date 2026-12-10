import { shallowRef } from 'vue'
import { api } from './api'

export const user = shallowRef(null)

export async function loadUser() {
  try {
    user.value = await api('/auth/me')
  } catch (error) {
    user.value = null
    if (error.status !== 401) throw error
  }
  return user.value
}
