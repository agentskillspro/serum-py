<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { Chart, registerables } from 'chart.js'

Chart.register(...registerables)

interface Props {
  data: {
    labels: string[]
    datasets: {
      label: string
      data: number[]
      borderColor?: string
      backgroundColor?: string
    }[]
  } | null
}

const props = defineProps<Props>()
const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

const defaultColors = [
  { border: 'rgb(99, 102, 241)', bg: 'rgba(99, 102, 241, 0.2)' },
  { border: 'rgb(16, 185, 129)', bg: 'rgba(16, 185, 129, 0.2)' },
]

function createChart() {
  if (!canvasRef.value || !props.data) return

  if (chart) {
    chart.destroy()
  }

  const datasets = props.data.datasets.map((ds, i) => ({
    ...ds,
    borderColor: ds.borderColor || defaultColors[i % defaultColors.length].border,
    backgroundColor: ds.backgroundColor || defaultColors[i % defaultColors.length].bg,
    pointBackgroundColor: ds.borderColor || defaultColors[i % defaultColors.length].border,
    pointRadius: 4,
  }))

  chart = new Chart(canvasRef.value, {
    type: 'radar',
    data: {
      labels: props.data.labels,
      datasets,
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
        },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${(ctx.parsed.r * 100).toFixed(1)}%`,
          },
        },
      },
      scales: {
        r: {
          beginAtZero: true,
          max: 1,
          ticks: {
            stepSize: 0.2,
            callback: (value) => `${(Number(value) * 100).toFixed(0)}%`,
          },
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
  <div class="h-64 w-full">
    <canvas ref="canvasRef" />
  </div>
</template>
