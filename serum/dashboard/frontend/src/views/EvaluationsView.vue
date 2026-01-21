<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const evaluations = ref<any[]>([])
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await api.get('/api/v1/evaluations')
    evaluations.value = res.data.evaluations
  } catch (error) {
    console.error('Failed to load evaluations:', error)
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

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString()
}
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-bold text-gray-900">Evaluations</h1>
      <button class="btn btn-primary">
        + Run Evaluation
      </button>
    </div>

    <div v-if="loading" class="text-center py-12 text-gray-500">
      Loading evaluations...
    </div>

    <div v-else-if="evaluations.length === 0" class="text-center py-12">
      <p class="text-gray-500 mb-4">No evaluations found.</p>
      <p class="text-sm text-gray-400">
        Run an evaluation using the CLI:
        <code class="bg-gray-100 px-2 py-1 rounded">serum test compare -f fp_xxx -m openai/gpt-4</code>
      </p>
    </div>

    <div v-else class="card">
      <table class="min-w-full divide-y divide-gray-200">
        <thead>
          <tr>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Test ID</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Model</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Fingerprint</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Version</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Score</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-200">
          <tr
            v-for="eval_ in evaluations"
            :key="eval_.test_id"
            class="hover:bg-gray-50 cursor-pointer"
            @click="router.push(`/evaluations/${eval_.test_id}`)"
          >
            <td class="px-4 py-3 text-sm font-mono text-gray-500">{{ eval_.test_id.slice(0, 12) }}...</td>
            <td class="px-4 py-3 text-sm text-gray-900">{{ eval_.model_name }}</td>
            <td class="px-4 py-3 text-sm text-gray-500">{{ eval_.fingerprint_id }}</td>
            <td class="px-4 py-3 text-sm text-gray-500">{{ eval_.fingerprint_version }}</td>
            <td class="px-4 py-3 text-sm font-medium" :class="getScoreColor(eval_.compatibility_score)">
              {{ eval_.compatibility_score !== null ? (eval_.compatibility_score * 100).toFixed(1) + '%' : '-' }}
            </td>
            <td class="px-4 py-3">
              <span
                class="px-2 py-1 text-xs rounded-full"
                :class="{
                  'bg-green-100 text-green-800': eval_.status === 'completed',
                  'bg-yellow-100 text-yellow-800': eval_.status === 'running',
                  'bg-red-100 text-red-800': eval_.status === 'failed',
                  'bg-gray-100 text-gray-800': eval_.status === 'pending',
                }"
              >
                {{ eval_.status }}
              </span>
            </td>
            <td class="px-4 py-3 text-sm text-gray-500">{{ formatDate(eval_.execution_timestamp) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
