/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}

declare module 'chartjs-chart-matrix' {
  import type { ChartComponent, ChartTypeRegistry } from 'chart.js'
  export const MatrixController: ChartComponent
  export const MatrixElement: ChartComponent

  module 'chart.js' {
    interface ChartTypeRegistry {
      matrix: {
        chartOptions: any
        datasetOptions: any
        defaultDataPoint: any
        metaExtensions: any
        parsedDataType: any
        scales: any
      }
    }
  }
}
