<script setup lang="ts">
import { useNotificationsStore } from '../../stores/notifications'

const store = useNotificationsStore()

function getIcon(type: string) {
  switch (type) {
    case 'success':
      return '✓'
    case 'error':
      return '✕'
    case 'warning':
      return '⚠'
    case 'info':
    default:
      return 'ℹ'
  }
}

function getBgClass(type: string) {
  switch (type) {
    case 'success':
      return 'bg-green-50 border-green-500'
    case 'error':
      return 'bg-red-50 border-red-500'
    case 'warning':
      return 'bg-yellow-50 border-yellow-500'
    case 'info':
    default:
      return 'bg-blue-50 border-blue-500'
  }
}

function getIconClass(type: string) {
  switch (type) {
    case 'success':
      return 'text-green-600'
    case 'error':
      return 'text-red-600'
    case 'warning':
      return 'text-yellow-600'
    case 'info':
    default:
      return 'text-blue-600'
  }
}
</script>

<template>
  <Teleport to="body">
    <div class="fixed top-4 right-4 z-50 space-y-2 max-w-sm">
      <TransitionGroup name="toast">
        <div
          v-for="notification in store.notifications"
          :key="notification.id"
          class="p-4 rounded-lg shadow-lg border-l-4"
          :class="getBgClass(notification.type)"
        >
          <div class="flex items-start">
            <span class="text-lg mr-3" :class="getIconClass(notification.type)">
              {{ getIcon(notification.type) }}
            </span>
            <div class="flex-1">
              <p class="font-medium text-gray-900">{{ notification.title }}</p>
              <p v-if="notification.message" class="text-sm text-gray-600 mt-1">
                {{ notification.message }}
              </p>
            </div>
            <button
              @click="store.remove(notification.id)"
              class="ml-3 text-gray-400 hover:text-gray-600"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}

.toast-enter-from {
  opacity: 0;
  transform: translateX(100%);
}

.toast-leave-to {
  opacity: 0;
  transform: translateX(100%);
}

.toast-move {
  transition: transform 0.3s ease;
}
</style>
