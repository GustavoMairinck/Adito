import { createRouter, createWebHashHistory, type RouteRecordRaw } from 'vue-router'

// Module routes
import inicioRoutes from '@/modules/inicio/router'
import dashboardRoutes from '@/modules/dashboard/router'
import chatRoutes from '@/modules/chat/router'
import dataExplorerRoutes from '@/modules/dataExplorer/router'
import adminRoutes from '@/modules/admin/router'
import settingsRoutes from '@/modules/settings/router'

// Desktop sem login: não há rota /login nem guarda de autenticação.
const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/inicio'
  },
  ...inicioRoutes,
  ...dashboardRoutes,
  ...chatRoutes,
  ...dataExplorerRoutes,
  ...adminRoutes,
  ...settingsRoutes,
  {
    path: '/:pathMatch(.*)*',
    redirect: '/inicio'
  }
]

// Hash history: o webview do Tauri serve arquivos estáticos, sem fallback para rotas profundas.
const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior() {
    return { top: 0, left: 0 }
  }
})

export default router
