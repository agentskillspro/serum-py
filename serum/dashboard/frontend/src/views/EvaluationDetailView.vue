<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'

const route = useRoute()
const evaluation = ref<any>(null)
const loading = ref(true)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    const res = await api.get(`/api/v1/evaluations/${route.params.id}`)
    evaluation.value = res.data
  } catch (e: any) {
    error.value = e.message || 'Failed to load evaluation'
  } finally {
    loading.value = false
  }
})

function getScoreColor(score: number | null): string {
  if (score === null) return 'text-gray-400'
  if (score >= 0.85) return 'text-assessment-excellent'
  if (score >= 0.75) return 'text-assessment-good'
  if (score >= 0.60) return 'text-assessment-moderate'
  if (score >= 0.40) return 'text-assessment-poor'
  return 'text-assessment-critical'
}

function getSeverityBadge(score: number | null): { text: string; class: string } {
  if (score === null) return { text: 'Unknown', class: 'bg-gray-100 text-gray-800' }
  if (score >= 0.85) return { text: 'Excellent', class: 'badge-excellent' }
  if (score >= 0.75) return { text: 'Good', class: 'badge-good' }
  if (score >= 0.60) return { text: 'Moderate', class: 'badge-moderate' }
  if (score >= 0.40) return { text: 'Poor', class: 'badge-poor' }
  return { text: 'Critical', class: 'badge-critical' }
}
</script>

<template>
  <div class="space-y-6">
    <div v-if="loading" class="text-center py-12 text-gray-500">
      Loading evaluation...
    </div>

    <div v-else-if="error" class="text-center py-12 text-red-500">
      {{ error }}
    </div>

    <template v-else-if="evaluation">
      <div class="flex items-center justify-between">
        <div>
          <h1 class="text-2xl font-bold text-gray-900">Evaluation Results</h1>
          <p class="text-gray-500 font-mono">{{ evaluation.test_id }}</p>
        </div>
        <span
          class="px-4 py-2 rounded-lg text-sm font-medium"
          :class="getSeverityBadge(evaluation.compatibility_score).class"
        >
          {{ getSeverityBadge(evaluation.compatibility_score).text }}
        </span>
      </div>

      <!-- Main Score -->
      <div class="card text-center">
        <p class="text-gray-500 mb-2">Compatibility Score</p>
        <p
          class="text-6xl font-bold"
          :class="getScoreColor(evaluation.compatibility_score)"
        >
          {{ evaluation.compatibility_score !== null ? (evaluation.compatibility_score * 100).toFixed(1) + '%' : '-' }}
        </p>
        <p class="text-sm text-gray-400 mt-2">
          Model: {{ evaluation.model_name }}
        </p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <!-- Details -->
        <div class="card">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">Details</h2>
          <dl class="space-y-3">
            <div class="flex justify-between">
              <dt class="text-gray-500">Fingerprint</dt>
              <dd class="font-medium">{{ evaluation.fingerprint_id }}</dd>
            </div>
            <div class="flex justify-between">
              <dt class="text-gray-500">Version</dt>
              <dd class="font-medium">{{ evaluation.fingerprint_version }}</dd>
            </div>
            <div class="flex justify-between">
              <dt class="text-gray-500">Test Modes</dt>
              <dd class="font-medium">{{ evaluation.test_modes?.join(', ') || 'N/A' }}</dd>
            </div>
            <div class="flex justify-between">
              <dt class="text-gray-500">Execution Time</dt>
              <dd class="font-medium">{{ evaluation.execution_time_seconds?.toFixed(1) || 'N/A' }}s</dd>
            </div>
          </dl>
        </div>

        <!-- Error Patterns -->
        <div class="card">
          <h2 class="text-lg font-semibold text-gray-900 mb-4">Error Patterns</h2>
          <div v-if="Object.keys(evaluation.error_patterns || {}).length === 0" class="text-gray-400">
            No error patterns detected
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="(count, pattern) in evaluation.error_patterns"
              :key="pattern"
              class="flex items-center justify-between"
            >
              <span class="text-gray-700 capitalize">{{ pattern.replace(/_/g, ' ') }}</span>
              <span
                class="px-2 py-1 rounded text-sm"
                :class="count > 5 ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'"
              >
                {{ count }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Drift Metrics -->
      <div class="card" v-if="evaluation.drift_metrics && Object.keys(evaluation.drift_metrics).length > 0">
        <h2 class="text-lg font-semibold text-gray-900 mb-4">Drift Metrics</h2>
        <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div
            v-for="(value, metric) in evaluation.drift_metrics"
            :key="metric"
            class="text-center p-4 bg-gray-50 rounded-lg"
          >
            <p class="text-2xl font-bold text-serum-600">{{ (value * 100).toFixed(1) }}%</p>
            <p class="text-sm text-gray-500 capitalize">{{ metric.replace(/_/g, ' ') }}</p>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
