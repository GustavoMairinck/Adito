import type { RouteRecordRaw } from 'vue-router'
import MainLayout from '@/common/components/layout/MainLayout.vue'

const InicioView = () => import('@/modules/inicio/views/InicioView.vue')
const InicioCatalogoView = () => import('@/modules/inicio/views/InicioCatalogoView.vue')
const InicioDetalheView = () => import('@/modules/inicio/views/InicioDetalheView.vue')

const inicioRoutes: RouteRecordRaw[] = [
  {
    path: '/inicio',
    component: MainLayout,
    children: [
      // 1º Nível: Visão Geral + Resumos de Pesquisa e Extensão
      { path: '', name: 'Inicio', component: InicioView, props: { initialTab: 'visao-geral' } },
      { path: 'painel', redirect: '/inicio' },
      { path: 'pesquisa', name: 'InicioPesquisaResumo', component: InicioView, props: { initialTab: 'pesquisa' } },
      { path: 'extensao', name: 'InicioExtensaoResumo', component: InicioView, props: { initialTab: 'extensao' } },

      // 2º Nível — Pesquisa e Produção
      { path: 'grupos', name: 'InicioGrupos', component: InicioCatalogoView, props: { tipo: 'grupos' } },
      { path: 'grupos/:id', name: 'InicioGrupoDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'grupo', id: String(r.params.id) }) },
      { path: 'pesquisadores', name: 'InicioPesquisadores', component: InicioCatalogoView, props: { tipo: 'pesquisadores' } },
      { path: 'pesquisadores/:id', name: 'InicioPesquisadorDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'pesquisador', id: String(r.params.id) }) },
      { path: 'estudantes', name: 'InicioEstudantes', component: InicioCatalogoView, props: { tipo: 'estudantes' } },
      { path: 'estudantes/:id', name: 'InicioEstudanteDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'estudante', id: String(r.params.id) }) },
      { path: 'areas', name: 'InicioAreas', component: InicioCatalogoView, props: { tipo: 'areas' } },
      { path: 'areas/:id', name: 'InicioAreaDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'area', id: String(r.params.id) }) },
      { path: 'projetos', name: 'InicioProjetos', component: InicioCatalogoView, props: { tipo: 'projetos' } },
      { path: 'projetos/:id', name: 'InicioProjetoDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'projeto', id: String(r.params.id) }) },
      { path: 'bolsas', name: 'InicioBolsas', component: InicioCatalogoView, props: { tipo: 'bolsas' } },
      { path: 'bolsas/:id', name: 'InicioBolsaDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'bolsa', id: String(r.params.id) }) },
      { path: 'producoes', name: 'InicioProducoes', component: InicioCatalogoView, props: { tipo: 'producoes' } },
      { path: 'producoes/:id', name: 'InicioProducaoDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'producao', id: String(r.params.id) }) },

      // 2º Nível — Extensão e Comunidade
      { path: 'extensao/acoes', name: 'InicioExtensaoAcoes', component: InicioCatalogoView, props: { tipo: 'extensao' } },
      { path: 'extensao/acoes/:id', name: 'InicioExtensaoAcaoDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'extensao', id: String(r.params.id) }) },
      { path: 'extensao/extensionistas', name: 'InicioExtensaoExtensionistas', component: InicioCatalogoView, props: { tipo: 'ext_extensionistas' } },
      { path: 'extensao/extensionistas/:id', name: 'InicioExtensaoExtensionistaDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'extensionista', id: String(r.params.id) }) },
      { path: 'extensao/temas', name: 'InicioExtensaoTemas', component: InicioCatalogoView, props: { tipo: 'ext_temas' } },
      { path: 'extensao/temas/:id', name: 'InicioExtensaoTemaDetalhe', component: InicioDetalheView, props: (r) => ({ tipo: 'tema_extensao', id: String(r.params.id) }) },
      { path: 'extensao/comunidade', name: 'InicioExtensaoComunidade', component: InicioCatalogoView, props: { tipo: 'ext_comunidade' } },
      { path: 'extensao/fomento', name: 'InicioExtensaoFomento', component: InicioCatalogoView, props: { tipo: 'ext_fomento' } },
      { path: 'extensao/pendencias', name: 'InicioExtensaoPendencias', component: InicioCatalogoView, props: { tipo: 'ext_pendencias' } },

      // Retrocompatibilidade para links numéricos legados /inicio/extensao/:id
      { path: 'extensao/:id(\\d+)', redirect: (to) => `/inicio/extensao/acoes/${to.params.id}` },
    ],
  },
]

export default inicioRoutes
