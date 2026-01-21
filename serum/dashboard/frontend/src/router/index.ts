import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from '../views/DashboardView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: DashboardView,
    },
    {
      path: '/fingerprints',
      name: 'fingerprints',
      component: () => import('../views/FingerprintsView.vue'),
    },
    {
      path: '/fingerprints/:id',
      name: 'fingerprint-detail',
      component: () => import('../views/FingerprintDetailView.vue'),
    },
    {
      path: '/evaluations',
      name: 'evaluations',
      component: () => import('../views/EvaluationsView.vue'),
    },
    {
      path: '/evaluations/:id',
      name: 'evaluation-detail',
      component: () => import('../views/EvaluationDetailView.vue'),
    },
    {
      path: '/exports',
      name: 'exports',
      component: () => import('../views/ExportHubView.vue'),
    },
  ],
})

export default router
