<script setup lang="ts">
interface Props {
  score: number | null
  showLabel?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  showLabel: true,
})

function getAssessment(score: number | null): { label: string; class: string } {
  if (score === null) return { label: 'Unknown', class: 'bg-gray-100 text-gray-800' }
  if (score >= 0.85) return { label: 'Excellent', class: 'badge-excellent' }
  if (score >= 0.75) return { label: 'Good', class: 'badge-good' }
  if (score >= 0.60) return { label: 'Moderate', class: 'badge-moderate' }
  if (score >= 0.40) return { label: 'Poor', class: 'badge-poor' }
  return { label: 'Critical', class: 'badge-critical' }
}

const assessment = getAssessment(props.score)
</script>

<template>
  <span
    class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium"
    :class="assessment.class"
  >
    <span v-if="props.score !== null" class="mr-1">
      {{ (props.score * 100).toFixed(0) }}%
    </span>
    <span v-if="props.showLabel">{{ assessment.label }}</span>
  </span>
</template>
