import { createRouter, createWebHashHistory, type RouteRecordRaw } from 'vue-router'
import { Home, Search, MapPin, Menu } from '@lucide/vue'
import HomeView from '@/views/HomeView.vue'

export interface TabDef {
  id: 'inicio' | 'buscar' | 'cerca' | 'mas'
  labelKey: string
  path: string
  icon: typeof Home
}

export const TABS: readonly TabDef[] = [
  { id: 'inicio', labelKey: 'nav.home', path: '/', icon: Home },
  { id: 'buscar', labelKey: 'nav.search', path: '/buscar', icon: Search },
  { id: 'cerca', labelKey: 'nav.nearby', path: '/cerca', icon: MapPin },
  { id: 'mas', labelKey: 'nav.more', path: '/mas', icon: Menu },
]

const routes: RouteRecordRaw[] = [
  { path: '/', component: HomeView, meta: { tab: 'home' } },
  { path: '/buscar', component: () => import('@/views/SearchView.vue'), meta: { tab: 'search' } },
  { path: '/cerca', component: () => import('@/views/NearbyView.vue'), meta: { tab: 'nearby' } },
  { path: '/mas', component: () => import('@/views/MoreView.vue'), meta: { tab: 'more' } },
  { path: '/transporte/:t', component: () => import('@/views/TransportView.vue'), meta: { parentTab: 'buscar' } },
  { path: '/linea/:t/:line', component: () => import('@/views/LineView.vue'), meta: { parentTab: 'buscar' } },
  { path: '/ruta/:t/:routeId', component: () => import('@/views/RouteView.vue'), meta: { parentTab: 'buscar' } },
  { path: '/parada/:t/:id', component: () => import('@/views/StopView.vue') },
  { path: '/planos', component: () => import('@/views/PlansView.vue'), meta: { parentTab: 'mas' } },
  { path: '/planos/:idx', component: () => import('@/views/PlanView.vue'), meta: { fullscreen: true, parentTab: 'mas' } },
  { path: '/tarifas', component: () => import('@/views/FaresView.vue'), meta: { parentTab: 'mas' } },
  { path: '/tiempo', component: () => import('@/views/WeatherView.vue'), meta: { parentTab: 'mas' } },
  { path: '/ayuda', component: () => import('@/views/HelpView.vue'), meta: { parentTab: 'mas' } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

export const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

export default router
