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
    }[]
  } | null
}

const props = defineProps<Props>()
const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

const colors = [
  { border: 'rgb(99, 102, 241)', bg: 'rgba(99, 102, 241, 0.1)' },
  { border: 'rgb(16, 185, 129)', bg: 'rgba(16, 185, 129, 0.1)' },
  { border: 'rgb(245, 158, 11)', bg: 'rgba(245, 158, 11, 0.1)' },
  { border: 'rgb(239, 68, 68)', bg: 'rgba(239, 68, 68, 0.1)' },
]

function createChart() {
  if (!canvasRef.value || !props.data) return

  if (chart) {
    chart.destroy()
  }

  const datasets = props.data.datasets.map((ds, i) => ({
    ...ds,
    borderColor: ds.borderColor || colors[i % colors.length].border,
    backgroundColor: colors[i % colors.length].bg,
    fill: true,
    tension: 0.4,
  }))

  chart = new Chart(canvasRef.value, {
    type: 'line',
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
          mode: 'index',
          intersect: false,
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${(ctx.parsed.y * 100).toFixed(1)}%`,
          },
        },
      },
      scales: {
        y: {
          beginAtZero: true,
          max: 1,
          ticks: {
            callback: (value) => `${(Number(value) * 100).toFixed(0)}%`,
          },
        },
      },
      interaction: {
        mode: 'nearest',
        axis: 'x',
        intersect: false,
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
