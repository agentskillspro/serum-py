<script setup lang="ts">
import AppHeader from './components/layout/AppHeader.vue'
import AppSidebar from './components/layout/AppSidebar.vue'
import ToastNotifications from './components/common/ToastNotifications.vue'
</script>

<template>
  <div class="min-h-screen bg-gray-100">
    <AppHeader />
    <div class="flex">
      <AppSidebar />
      <main class="flex-1 p-6">
        <RouterView />
      </main>
    </div>
    <ToastNotifications />
  </div>
</template>
