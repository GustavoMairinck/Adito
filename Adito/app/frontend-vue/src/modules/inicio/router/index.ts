import type { RouteRecordRaw } from 'vue-router'
import MainLayout from '@/common/components/layout/MainLayout.vue'

const inicioRoutes: RouteRecordRaw[] = [
  {
    path: '/inicio',
    component: MainLayout,
    children: [
      {
        path: '',
        name: 'Inicio',
        component: () => import('@/modules/inicio/views/InicioView.vue'),
      },
    ],
  },
]

export default inicioRoutes
