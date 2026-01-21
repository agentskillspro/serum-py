<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { Chart, registerables } from 'chart.js'
import { MatrixController, MatrixElement } from 'chartjs-chart-matrix'

Chart.register(...registerables, MatrixController, MatrixElement)

interface Props {
  data: {
    models: string[]
    versions: string[]
    scores: number[][]
  } | null
}

const props = defineProps<Props>()
const canvasRef = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

const chartData = computed(() => {
  if (!props.data) return null

  const dataPoints: { x: number; y: number; v: number }[] = []

  props.data.scores.forEach((row, yi) => {
    row.forEach((score, xi) => {
      dataPoints.push({ x: xi, y: yi, v: score })
    })
  })

  return {
    datasets: [
      {
        label: 'Compatibility Score',
        data: dataPoints,
        backgroundColor(ctx: any) {
          const value = ctx.dataset.data[ctx.dataIndex]?.v ?? 0
          if (value >= 0.85) return 'rgba(16, 185, 129, 0.8)'
          if (value >= 0.75) return 'rgba(59, 130, 246, 0.8)'
          if (value >= 0.6) return 'rgba(251, 191, 36, 0.8)'
          if (value >= 0.4) return 'rgba(249, 115, 22, 0.8)'
          return 'rgba(239, 68, 68, 0.8)'
        },
        width: ({ chart }: any) => (chart.chartArea?.width || 0) / props.data!.models.length - 2,
        height: ({ chart }: any) => (chart.chartArea?.height || 0) / props.data!.versions.length - 2,
      },
    ],
  }
})

function createChart() {
  if (!canvasRef.value || !chartData.value || !props.data) return

  if (chart) {
    chart.destroy()
  }

  chart = new Chart(canvasRef.value, {
    type: 'matrix' as any,
    data: chartData.value as any,
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            title: () => '',
            label: (ctx: any) => {
              const { x, y, v } = ctx.dataset.data[ctx.dataIndex]
              const model = props.data!.models[x]
              const version = props.data!.versions[y]
              return `${model} v${version}: ${(v * 100).toFixed(1)}%`
            },
          },
        },
      },
      scales: {
        x: {
          type: 'category',
          labels: props.data.models,
          offset: true,
          grid: { display: false },
          ticks: { display: true },
        },
        y: {
          type: 'category',
          labels: props.data.versions,
          offset: true,
          grid: { display: false },
          ticks: { display: true },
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
