<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()

const stats = ref({
  fingerprints: 0,
  evaluations: 0,
  status: 'loading',
})

const recentEvaluations = ref<any[]>([])
const loading = ref(true)

onMounted(async () => {
  try {
    const healthRes = await api.get('/health')
    stats.value = {
      fingerprints: healthRes.data.fingerprint_count,
      evaluations: healthRes.data.evaluation_count,
      status: healthRes.data.status,
    }

    const evalRes = await api.get('/api/v1/evaluations', { params: { limit: 5 } })
    recentEvaluations.value = evalRes.data.evaluations
  } catch (error) {
    console.error('Failed to load dashboard data:', error)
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
</script>

<template>
  <div class="space-y-6">
    <h1 class="text-2xl font-bold text-gray-900">Dashboard</h1>

    <!-- Stats Cards -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div class="card">
        <div class="flex items-center">
          <div class="flex-shrink-0 p-3 bg-serum-100 rounded-lg">
            <svg class="w-6 h-6 text-serum-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 11c0 3.517-1.009 6.799-2.753 9.571m-3.44-2.04l.054-.09A13.916 13.916 0 008 11a4 4 0 118 0c0 1.017-.07 2.019-.203 3m-2.118 6.844A21.88 21.88 0 0015.171 17m3.839 1.132c.645-2.266.99-4.659.99-7.132A8 8 0 008 4.07M3 15.364c.64-1.319 1-2.8 1-4.364 0-1.457.39-2.823 1.07-4"/>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">Fingerprints</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.fingerprints }}</p>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="flex items-center">
          <div class="flex-shrink-0 p-3 bg-green-100 rounded-lg">
            <svg class="w-6 h-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">Evaluations</p>
            <p class="text-2xl font-semibold text-gray-900">{{ stats.evaluations }}</p>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="flex items-center">
          <div class="flex-shrink-0 p-3" :class="stats.status === 'ok' ? 'bg-green-100' : 'bg-red-100'" style="border-radius: 8px;">
            <svg class="w-6 h-6" :class="stats.status === 'ok' ? 'text-green-600' : 'text-red-600'" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
            </svg>
          </div>
          <div class="ml-4">
            <p class="text-sm font-medium text-gray-500">System Status</p>
            <p class="text-2xl font-semibold" :class="stats.status === 'ok' ? 'text-green-600' : 'text-red-600'">
              {{ stats.status === 'ok' ? 'Healthy' : 'Error' }}
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- Quick Actions -->
    <div class="card">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h2>
      <div class="flex flex-wrap gap-4">
        <RouterLink to="/fingerprints" class="btn btn-primary">
          View Fingerprints
        </RouterLink>
        <RouterLink to="/evaluations" class="btn btn-secondary">
          Run Evaluation
        </RouterLink>
        <RouterLink to="/exports" class="btn btn-secondary">
          Export Hub
        </RouterLink>
      </div>
    </div>

    <!-- Recent Evaluations -->
    <div class="card">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">Recent Evaluations</h2>
      <div v-if="loading" class="text-center py-8 text-gray-500">
        Loading...
      </div>
      <div v-else-if="recentEvaluations.length === 0" class="text-center py-8 text-gray-500">
        No evaluations yet. Run your first evaluation to see results here.
      </div>
      <table v-else class="min-w-full divide-y divide-gray-200">
        <thead>
          <tr>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Model</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Fingerprint</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Score</th>
            <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-gray-200">
          <tr
            v-for="eval_ in recentEvaluations"
            :key="eval_.test_id"
            class="hover:bg-gray-50 cursor-pointer"
            @click="router.push(`/evaluations/${eval_.test_id}`)"
          >
            <td class="px-4 py-3 text-sm text-gray-900">{{ eval_.model_name }}</td>
            <td class="px-4 py-3 text-sm text-gray-500">{{ eval_.fingerprint_id }}</td>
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
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
