<script setup lang="ts">
interface Props {
  title?: string
  padding?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  padding: true,
})
</script>

<template>
  <div class="bg-white rounded-lg shadow-sm border border-gray-200" :class="{ 'p-6': props.padding }">
    <h3 v-if="props.title" class="text-lg font-semibold text-gray-900 mb-4">
      {{ props.title }}
    </h3>
    <slot />
  </div>
</template>
