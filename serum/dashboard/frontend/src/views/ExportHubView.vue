<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api'

const formats = ref<any[]>([])
const fingerprints = ref<any[]>([])
const loading = ref(true)

const selectedFingerprint = ref('')
const selectedFormat = ref('')
const repoId = ref('')
const isPrivate = ref(false)
const exporting = ref(false)
const exportResult = ref<any>(null)

onMounted(async () => {
  try {
    const [formatsRes, fpRes] = await Promise.all([
      api.get('/api/v1/export/formats'),
      api.get('/api/v1/fingerprints'),
    ])
    formats.value = formatsRes.data
    fingerprints.value = fpRes.data.fingerprints
  } catch (error) {
    console.error('Failed to load export data:', error)
  } finally {
    loading.value = false
  }
})

async function handleExport() {
  if (!selectedFingerprint.value || !selectedFormat.value) return

  exporting.value = true
  exportResult.value = null

  try {
    let endpoint = `/api/v1/export/${selectedFormat.value}`
    let payload: any = {
      fingerprint_id: selectedFingerprint.value,
    }

    if (selectedFormat.value === 'huggingface') {
      payload.repo_id = repoId.value
      payload.private = isPrivate.value
    }

    const res = await api.post(endpoint, payload)
    exportResult.value = res.data
  } catch (error: any) {
    exportResult.value = {
      success: false,
      errors: [error.message || 'Export failed'],
    }
  } finally {
    exporting.value = false
  }
}

function getFormatIcon(id: string): string {
  const icons: Record<string, string> = {
    inspect: '🔍',
    'lm-eval': '📊',
    huggingface: '🤗',
  }
  return icons[id] || '📦'
}
</script>

<template>
  <div class="space-y-6">
    <h1 class="text-2xl font-bold text-gray-900">Export Hub</h1>

    <div v-if="loading" class="text-center py-12 text-gray-500">
      Loading...
    </div>

    <template v-else>
      <!-- Format Cards -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div
          v-for="format in formats"
          :key="format.id"
          class="card cursor-pointer transition-all"
          :class="selectedFormat === format.id ? 'ring-2 ring-serum-500' : 'hover:shadow-lg'"
          @click="selectedFormat = format.id"
        >
          <div class="text-3xl mb-2">{{ getFormatIcon(format.id) }}</div>
          <h3 class="text-lg font-semibold text-gray-900">{{ format.name }}</h3>
          <p class="text-sm text-gray-500 mt-1">{{ format.description }}</p>
        </div>
      </div>

      <!-- Export Form -->
      <div class="card" v-if="selectedFormat">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Export Settings</h2>

        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Select Fingerprint
            </label>
            <select v-model="selectedFingerprint" class="input">
              <option value="">Choose a fingerprint...</option>
              <option
                v-for="fp in fingerprints"
                :key="fp.fingerprint_id"
                :value="fp.fingerprint_id"
              >
                {{ fp.domain_name }} ({{ fp.fingerprint_id }})
              </option>
            </select>
          </div>

          <template v-if="selectedFormat === 'huggingface'">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Repository ID
              </label>
              <input
                v-model="repoId"
                type="text"
                placeholder="username/dataset-name"
                class="input"
              />
              <p class="text-xs text-gray-400 mt-1">
                Format: username/dataset-name or org/dataset-name
              </p>
            </div>

            <div class="flex items-center">
              <input
                v-model="isPrivate"
                type="checkbox"
                id="private"
                class="rounded border-gray-300 text-serum-600 focus:ring-serum-500"
              />
              <label for="private" class="ml-2 text-sm text-gray-700">
                Private repository
              </label>
            </div>
          </template>

          <button
            @click="handleExport"
            :disabled="!selectedFingerprint || exporting || (selectedFormat === 'huggingface' && !repoId)"
            class="btn btn-primary w-full"
            :class="{ 'opacity-50 cursor-not-allowed': !selectedFingerprint || exporting }"
          >
            {{ exporting ? 'Exporting...' : 'Export' }}
          </button>
        </div>

        <!-- Export Result -->
        <div v-if="exportResult" class="mt-6 p-4 rounded-lg" :class="exportResult.success ? 'bg-green-50' : 'bg-red-50'">
          <div v-if="exportResult.success" class="text-green-800">
            <p class="font-semibold">Export successful!</p>
            <p v-if="exportResult.repo_url" class="text-sm mt-1">
              URL: <a :href="exportResult.repo_url" target="_blank" class="underline">{{ exportResult.repo_url }}</a>
            </p>
            <p v-if="exportResult.output_path" class="text-sm mt-1">
              Output: {{ exportResult.output_path }}
            </p>
            <p class="text-sm mt-1">Tasks exported: {{ exportResult.task_count }}</p>
          </div>
          <div v-else class="text-red-800">
            <p class="font-semibold">Export failed</p>
            <ul class="text-sm mt-1 list-disc list-inside">
              <li v-for="err in exportResult.errors" :key="err">{{ err }}</li>
            </ul>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
