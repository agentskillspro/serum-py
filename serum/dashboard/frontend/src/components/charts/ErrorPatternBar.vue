<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { Chart, registerables } from 'chart.js'

Chart.register(...registerables)

interface Props {
  data: Record<string, number> | null
}

const props = defineProps<Props>()
const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

function getBarColor(pattern: string): string {
  const colorMap: Record<string, string> = {
    format_drift: 'rgba(239, 68, 68, 0.8)',
    semantic_drift: 'rgba(249, 115, 22, 0.8)',
    style_deviation: 'rgba(251, 191, 36, 0.8)',
    missing_info: 'rgba(59, 130, 246, 0.8)',
    hallucination: 'rgba(139, 92, 246, 0.8)',
  }
  return colorMap[pattern] || 'rgba(107, 114, 128, 0.8)'
}

function createChart() {
  if (!canvasRef.value || !props.data) return

  if (chart) {
    chart.destroy()
  }

  const labels = Object.keys(props.data).map((k) => k.replace(/_/g, ' '))
  const values = Object.values(props.data)
  const colors = Object.keys(props.data).map(getBarColor)

  chart = new Chart(canvasRef.value, {
    type: 'bar',
    data: {
      labels,
      datasets: [
        {
          label: 'Count',
          data: values,
          backgroundColor: colors,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: 'y',
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.parsed.x} occurrences`,
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          ticks: {
            stepSize: 1,
          },
        },
        y: {
          grid: { display: false },
        },
      },
    },
  })
}

onMounted(() => {
  if (props.data) createChart()
})

watch(() => props.data, createChart)
</script>

<template>
  <div class="h-48 w-full">
    <canvas ref="canvasRef" />
  </div>
</template>
