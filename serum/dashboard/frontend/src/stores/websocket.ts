import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useNotificationsStore } from './notifications'
import { useEvaluationsStore } from './evaluations'

export interface ProgressMessage {
  task_id: string
  type: 'progress' | 'completed' | 'error'
  message: string
  current?: number
  total?: number
  result?: any
  error?: string
}

export const useWebSocketStore = defineStore('websocket', () => {
  const socket = ref<WebSocket | null>(null)
  const connected = ref(false)
  const currentTaskId = ref<string | null>(null)
  const progress = ref<ProgressMessage | null>(null)

  const isConnected = computed(() => connected.value)
  const progressPercent = computed(() => {
    if (!progress.value?.current || !progress.value?.total) return 0
    return Math.round((progress.value.current / progress.value.total) * 100)
  })

  function connect(taskId: string) {
    if (socket.value) {
      socket.value.close()
    }

    currentTaskId.value = taskId
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws/progress/${taskId}`

    socket.value = new WebSocket(wsUrl)

    socket.value.onopen = () => {
      connected.value = true
    }

    socket.value.onmessage = (event) => {
      const message: ProgressMessage = JSON.parse(event.data)
      progress.value = message

      const evaluationsStore = useEvaluationsStore()
      const notificationsStore = useNotificationsStore()

      if (message.type === 'completed') {
        evaluationsStore.updateEvaluationStatus(taskId, 'completed', message.result?.compatibility_score)
        notificationsStore.success('Evaluation Complete', `Score: ${(message.result?.compatibility_score * 100).toFixed(1)}%`)
        disconnect()
      } else if (message.type === 'error') {
        evaluationsStore.updateEvaluationStatus(taskId, 'failed')
        notificationsStore.error('Evaluation Failed', message.error)
        disconnect()
      }
    }

    socket.value.onerror = () => {
      const notificationsStore = useNotificationsStore()
      notificationsStore.error('Connection Error', 'WebSocket connection failed')
    }

    socket.value.onclose = () => {
      connected.value = false
    }
  }

  function disconnect() {
    if (socket.value) {
      socket.value.close()
      socket.value = null
    }
    connected.value = false
    currentTaskId.value = null
    progress.value = null
  }

  function resetProgress() {
    progress.value = null
  }

  return {
    socket,
    connected,
    currentTaskId,
    progress,
    isConnected,
    progressPercent,
    connect,
    disconnect,
    resetProgress,
  }
})
