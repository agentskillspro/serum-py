import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../api'

export interface Fingerprint {
  fingerprint_id: string
  domain_name: string
  domain_type: string
  current_version: string
  version_history: string[]
  document_count: number
  instruction_count: number
  baseline_models: string[]
  domain_keywords: string[]
  created_at: string
  updated_at: string
}

export const useFingerprintsStore = defineStore('fingerprints', () => {
  const fingerprints = ref<Fingerprint[]>([])
  const currentFingerprint = ref<Fingerprint | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const fingerprintCount = computed(() => fingerprints.value.length)

  async function fetchFingerprints() {
    loading.value = true
    error.value = null
    try {
      const res = await api.get('/api/v1/fingerprints')
      fingerprints.value = res.data.fingerprints
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch fingerprints'
    } finally {
      loading.value = false
    }
  }

  async function fetchFingerprint(id: string) {
    loading.value = true
    error.value = null
    try {
      const res = await api.get(`/api/v1/fingerprints/${id}`)
      currentFingerprint.value = res.data
      return res.data
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch fingerprint'
      return null
    } finally {
      loading.value = false
    }
  }

  async function createFingerprint(data: {
    domain_name: string
    domain_type: string
    document_paths: string[]
    baseline_models: string[]
    initial_version?: string
  }) {
    loading.value = true
    error.value = null
    try {
      const res = await api.post('/api/v1/fingerprints', data)
      await fetchFingerprints()
      return res.data
    } catch (e: any) {
      error.value = e.message || 'Failed to create fingerprint'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function deleteFingerprint(id: string) {
    loading.value = true
    error.value = null
    try {
      await api.delete(`/api/v1/fingerprints/${id}`)
      fingerprints.value = fingerprints.value.filter((f) => f.fingerprint_id !== id)
      if (currentFingerprint.value?.fingerprint_id === id) {
        currentFingerprint.value = null
      }
    } catch (e: any) {
      error.value = e.message || 'Failed to delete fingerprint'
      throw e
    } finally {
      loading.value = false
    }
  }

  function clearError() {
    error.value = null
  }

  return {
    fingerprints,
    currentFingerprint,
    loading,
    error,
    fingerprintCount,
    fetchFingerprints,
    fetchFingerprint,
    createFingerprint,
    deleteFingerprint,
    clearError,
  }
})
