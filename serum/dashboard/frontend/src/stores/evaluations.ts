import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../api'

export interface Evaluation {
  test_id: string
  fingerprint_id: string
  fingerprint_version: string
  model_name: string
  compatibility_score: number | null
  status: 'pending' | 'running' | 'completed' | 'failed'
  test_modes: string[]
  error_patterns: Record<string, number>
  drift_metrics: Record<string, number>
  execution_time_seconds: number | null
  execution_timestamp: string | null
}

export const useEvaluationsStore = defineStore('evaluations', () => {
  const evaluations = ref<Evaluation[]>([])
  const currentEvaluation = ref<Evaluation | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const runningTaskId = ref<string | null>(null)

  const evaluationCount = computed(() => evaluations.value.length)
  const completedCount = computed(() => evaluations.value.filter((e) => e.status === 'completed').length)
  const runningCount = computed(() => evaluations.value.filter((e) => e.status === 'running').length)

  async function fetchEvaluations() {
    loading.value = true
    error.value = null
    try {
      const res = await api.get('/api/v1/evaluations')
      evaluations.value = res.data.evaluations
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch evaluations'
    } finally {
      loading.value = false
    }
  }

  async function fetchEvaluation(id: string) {
    loading.value = true
    error.value = null
    try {
      const res = await api.get(`/api/v1/evaluations/${id}`)
      currentEvaluation.value = res.data
      return res.data
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch evaluation'
      return null
    } finally {
      loading.value = false
    }
  }

  async function runEvaluation(data: {
    fingerprint_id: string
    fingerprint_version?: string
    model_config: {
      provider_model: string
      provider_api_key: string
      provider_url?: string
    }
    test_modes?: string[]
    baseline_model?: string
  }) {
    loading.value = true
    error.value = null
    try {
      const res = await api.post('/api/v1/evaluations/run', data)
      runningTaskId.value = res.data.task_id
      return res.data
    } catch (e: any) {
      error.value = e.message || 'Failed to start evaluation'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function getCompatibilityMatrix(fingerprintId: string) {
    try {
      const res = await api.get(`/api/v1/evaluations/matrix/${fingerprintId}`)
      return res.data
    } catch (e: any) {
      error.value = e.message || 'Failed to fetch compatibility matrix'
      return null
    }
  }

  function updateEvaluationStatus(testId: string, status: Evaluation['status'], score?: number) {
    const eval_ = evaluations.value.find((e) => e.test_id === testId)
    if (eval_) {
      eval_.status = status
      if (score !== undefined) {
        eval_.compatibility_score = score
      }
    }
  }

  function clearError() {
    error.value = null
  }

  return {
    evaluations,
    currentEvaluation,
    loading,
    error,
    runningTaskId,
    evaluationCount,
    completedCount,
    runningCount,
    fetchEvaluations,
    fetchEvaluation,
    runEvaluation,
    getCompatibilityMatrix,
    updateEvaluationStatus,
    clearError,
  }
})
