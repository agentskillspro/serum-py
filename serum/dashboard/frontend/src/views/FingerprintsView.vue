<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

interface Fingerprint {
  fingerprint_id: string
  domain_name: string
  domain_type: string
  current_version: string
  document_count: number
  baseline_models: string[]
  domain_keywords: string[]
}

const router = useRouter()
const fingerprints = ref<Fingerprint[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    const res = await api.get('/api/v1/fingerprints')
    fingerprints.value = res.data.fingerprints
  } catch (e: any) {
    error.value = e.message || 'Failed to load fingerprints'
  } finally {
    loading.value = false
  }
})

function getDomainTypeColor(type: string): string {
  const colors: Record<string, string> = {
    legal: 'bg-purple-100 text-purple-800',
    medical: 'bg-red-100 text-red-800',
    technical: 'bg-blue-100 text-blue-800',
    financial: 'bg-green-100 text-green-800',
    general: 'bg-gray-100 text-gray-800',
  }
  return colors[type] || colors.general
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900">Fingerprints</h1>
      <button class="btn btn-primary">
        + Create Fingerprint
      </button>
    </div>

    <div v-if="loading" class="text-center py-12 text-gray-500">
      Loading fingerprints...
    </div>

    <div v-else-if="error" class="text-center py-12 text-red-500">
      {{ error }}
    </div>

    <div v-else-if="fingerprints.length === 0" class="text-center py-12">
      <p class="text-gray-500 mb-4">No fingerprints found.</p>
      <p class="text-sm text-gray-400">
        Create your first fingerprint using the CLI:
        <code class="bg-gray-100 px-2 py-1 rounded">serum fingerprint create --name "My Domain" --documents ./docs/</code>
      </p>
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <div
        v-for="fp in fingerprints"
        :key="fp.fingerprint_id"
        class="card hover:shadow-lg transition-shadow cursor-pointer"
        @click="router.push(`/fingerprints/${fp.fingerprint_id}`)"
      >
        <div class="flex items-start justify-between">
          <div>
            <h3 class="text-lg font-semibold text-gray-900">{{ fp.domain_name }}</h3>
            <p class="text-sm text-gray-500 mt-1">{{ fp.fingerprint_id }}</p>
          </div>
          <span
            class="px-2 py-1 text-xs rounded-full"
            :class="getDomainTypeColor(fp.domain_type)"
          >
            {{ fp.domain_type }}
          </span>
        </div>

        <div class="mt-4 space-y-2">
          <div class="flex items-center text-sm text-gray-600">
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
            </svg>
            {{ fp.document_count }} documents
          </div>
          <div class="flex items-center text-sm text-gray-600">
            <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z"/>
            </svg>
            v{{ fp.current_version }}
          </div>
        </div>

        <div class="mt-4 flex flex-wrap gap-1">
          <span
            v-for="keyword in fp.domain_keywords.slice(0, 3)"
            :key="keyword"
            class="px-2 py-0.5 text-xs bg-serum-50 text-serum-700 rounded"
          >
            {{ keyword }}
          </span>
          <span
            v-if="fp.domain_keywords.length > 3"
            class="px-2 py-0.5 text-xs text-gray-400"
          >
            +{{ fp.domain_keywords.length - 3 }} more
          </span>
        </div>
      </div>
    </div>
  </div>
</template>
