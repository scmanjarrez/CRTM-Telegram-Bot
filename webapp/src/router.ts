import { createRouter, createWebHashHistory, type RouteRecordRaw } from 'vue-router'
import { Home, Search, MapPin, Menu } from '@lucide/vue'
import HomeView from '@/views/HomeView.vue'

export interface TabDef {
  id: 'inicio' | 'buscar' | 'cerca' | 'mas'
  label: string
  path: string
  icon: typeof Home
}

export const TABS: readonly TabDef[] = [
  { id: 'inicio', label: 'Inicio', path: '/', icon: Home },
  { id: 'buscar', label: 'Buscar', path: '/buscar', icon: Search },
  { id: 'cerca', label: 'Cerca', path: '/cerca', icon: MapPin },
  { id: 'mas', label: 'Más', path: '/mas', icon: Menu },
]

const routes: RouteRecordRaw[] = [
  { path: '/', component: HomeView, meta: { tab: 'home' } },
  { path: '/buscar', component: () => import('@/views/SearchView.vue'), meta: { tab: 'search' } },
  { path: '/cerca', component: () => import('@/views/NearbyView.vue'), meta: { tab: 'nearby' } },
  { path: '/mas', component: () => import('@/views/MoreView.vue'), meta: { tab: 'more' } },
  { path: '/transporte/:t', component: () => import('@/views/TransportView.vue') },
  { path: '/linea/:t/:line', component: () => import('@/views/LineView.vue') },
  { path: '/ruta/:t/:routeId', component: () => import('@/views/RouteView.vue') },
  { path: '/parada/:t/:id', component: () => import('@/views/StopView.vue') },
  { path: '/planos', component: () => import('@/views/PlansView.vue') },
  { path: '/planos/:idx', component: () => import('@/views/PlanView.vue') },
  { path: '/tarifas', component: () => import('@/views/FaresView.vue') },
  { path: '/tiempo', component: () => import('@/views/WeatherView.vue') },
  { path: '/ayuda', component: () => import('@/views/HelpView.vue') },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

export const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

export default router
