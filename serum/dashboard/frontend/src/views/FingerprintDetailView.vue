<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'

const route = useRoute()
const fingerprint = ref<any>(null)
const loading = ref(true)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    const res = await api.get(`/api/v1/fingerprints/${route.params.id}`)
    fingerprint.value = res.data
  } catch (e: any) {
    error.value = e.message || 'Failed to load fingerprint'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <div v-if="loading" class="text-center py-12 text-gray-500">
      Loading fingerprint...
    </div>

    <div v-else-if="error" class="text-center py-12 text-red-500">
      {{ error }}
    </div>

    <template v-else-if="fingerprint">
      <div class="flex items-center justify-between">
        <div>
          <h1 class="text-2xl font-bold text-gray-900">{{ fingerprint.domain_name }}</h1>
          <p class="text-gray-500">{{ fingerprint.fingerprint_id }}</p>
        </div>
        <div class="flex gap-2">
          <button class="btn btn-primary">Run Evaluation</button>
          <button class="btn btn-secondary">Export</button>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div class="card">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">Details</h2>
          <dl class="space-y-3">
            <div class="flex justify-between">
              <dt class="text-gray-500">Domain Type</dt>
              <dd class="font-medium">{{ fingerprint.domain_type }}</dd>
            </div>
            <div class="flex justify-between">
              <dt class="text-gray-500">Version</dt>
              <dd class="font-medium">{{ fingerprint.current_version }}</dd>
            </div>
            <div class="flex justify-between">
              <dt class="text-gray-500">Documents</dt>
              <dd class="font-medium">{{ fingerprint.document_count }}</dd>
            </div>
            <div class="flex justify-between">
              <dt class="text-gray-500">Instructions</dt>
              <dd class="font-medium">{{ fingerprint.instruction_count || 'N/A' }}</dd>
            </div>
          </dl>
        </div>

        <div class="card">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">Baseline Models</h2>
          <ul class="space-y-2">
            <li
              v-for="model in fingerprint.baseline_models"
              :key="model"
              class="flex items-center text-gray-700"
            >
              <svg class="w-4 h-4 mr-2 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/>
              </svg>
              {{ model }}
            </li>
            <li v-if="fingerprint.baseline_models.length === 0" class="text-gray-400">
              No baseline models
            </li>
          </ul>
        </div>
      </div>

      <div class="card">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Domain Keywords</h2>
        <div class="flex flex-wrap gap-2">
          <span
            v-for="keyword in fingerprint.domain_keywords"
            :key="keyword"
            class="px-3 py-1 bg-serum-50 text-serum-700 rounded-full text-sm"
          >
            {{ keyword }}
          </span>
        </div>
      </div>

      <div class="card">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Version History</h2>
        <div class="space-y-2">
          <div
            v-for="version in fingerprint.version_history"
            :key="version"
            class="flex items-center justify-between py-2 border-b last:border-0"
          >
            <span class="font-mono text-gray-700">v{{ version }}</span>
            <span
              v-if="version === fingerprint.current_version"
              class="px-2 py-0.5 text-xs bg-green-100 text-green-800 rounded"
            >
              Current
            </span>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
