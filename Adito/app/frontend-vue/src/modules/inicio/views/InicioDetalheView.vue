<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import {
  AlertCircle,
  ArrowLeft,
  Award,
  BookOpen,
  Compass,
  ExternalLink,
  FolderKanban,
  GraduationCap,
  Handshake,
  Home,
  Info,
  Layers,
  RefreshCw,
  Tag,
  Users,
} from 'lucide-vue-next'
import { useAtualizacoes } from '@/common/composables/useAtualizacoes'
import { openExternalUrl } from '@/common/utils/externalUrl'
import { formatDateValue } from '@/modules/chat/utils/format'
import InicioPortalNav from '../components/InicioPortalNav.vue'
import { useInicioDetalhe } from '../composables/useInicioPortal'
import type { PortalDetailKey } from '../types'

const props = defineProps<{
  tipo: PortalDetailKey
  id: string
}>()

const { data, loading, notFound, error, fetchDetalhe } = useInicioDetalhe()

const CATALOG_PARENT: Record<PortalDetailKey, { label: string; to: string; icon: typeof Users }> = {
  pesquisador: { label: 'Pesquisadores', to: '/inicio/pesquisadores', icon: Users },
  estudante: { label: 'Estudantes', to: '/inicio/estudantes', icon: GraduationCap },
  grupo: { label: 'Grupos de Pesquisa', to: '/inicio/grupos', icon: Layers },
  projeto: { label: 'Projetos de Pesquisa', to: '/inicio/projetos', icon: FolderKanban },
  bolsa: { label: 'Bolsas e Orientações', to: '/inicio/bolsas', icon: Award },
  producao: { label: 'Produção Científica', to: '/inicio/producoes', icon: BookOpen },
  area: { label: 'Áreas de Conhecimento', to: '/inicio/areas', icon: Compass },
  extensao: { label: 'Ações de Extensão', to: '/inicio/extensao/acoes', icon: Handshake },
  extensionista: { label: 'Extensionistas', to: '/inicio/extensao/extensionistas', icon: Users },
  tema_extensao: { label: 'Temas de Extensão', to: '/inicio/extensao/temas', icon: Tag },
}

const parentInfo = computed(() => CATALOG_PARENT[props.tipo])

function load() {
  void fetchDetalhe(props.tipo, props.id)
}

watch(
  () => [props.tipo, props.id],
  () => load(),
)

const { dadosReloadSeq } = useAtualizacoes()
watch(dadosReloadSeq, (seq) => {
  if (seq > 0) load()
})

onMounted(() => load())

const d = computed<Record<string, any>>(() => (data.value ?? {}) as Record<string, any>)

const titleText = computed(() =>
  String(d.value.nome || d.value.titulo || d.value.titulo_plano || 'Detalhes'),
)

function fmtInt(val: unknown): string {
  const n = Number(val)
  return Number.isFinite(n) ? new Intl.NumberFormat('pt-BR').format(n) : '0'
}

function fmtMoney(val: unknown): string {
  const n = Number(val)
  if (!Number.isFinite(n) || n <= 0) return 'Não informado'
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(n)
}
</script>

<template>
  <div class="min-h-full bg-primary p-4 text-text-primary md:p-8">
    <div class="mx-auto max-w-6xl space-y-6">
      <!-- Cabeçalho fixo padronizado com o Painel -->
      <header class="flex flex-wrap items-start justify-between gap-4">
        <div class="space-y-1.5">
          <h1 class="flex items-center gap-3 text-3xl font-bold tracking-[-0.03em] text-text-primary">
            <Home class="h-8 w-8 text-accent" stroke-width="1.75" />
            Início
          </h1>
          <p class="max-w-3xl text-sm text-text-secondary">
            Indicadores de <strong>Pesquisa</strong> e <strong>Extensão</strong> do <strong>IFES Campus Serra</strong>.
          </p>
        </div>

        <button
          type="button"
          data-testid="inicio-atualizar-btn"
          :disabled="loading"
          title="Recarregar indicadores e dados da base"
          class="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3.5 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)] disabled:opacity-50"
          @click="load"
        >
          <RefreshCw :class="['h-3.5 w-3.5', { 'animate-spin': loading }]" />
          Atualizar dados
        </button>
      </header>

      <InicioPortalNav
        :breadcrumbs="[
          { label: 'Início', to: '/inicio' },
          { label: parentInfo.label, to: parentInfo.to },
          { label: loading ? 'Carregando...' : titleText },
        ]"
      />

      <!-- Loading -->
      <div v-if="loading && !data" class="space-y-4">
        <div class="h-28 animate-pulse rounded-2xl border border-border-subtle bg-surface" />
        <div class="h-48 animate-pulse rounded-2xl border border-border-subtle bg-surface" />
      </div>

      <!-- 404 -->
      <div
        v-else-if="notFound"
        data-testid="detalhe-nao-encontrado"
        class="rounded-2xl border border-border-subtle bg-surface p-10 text-center space-y-3"
      >
        <p class="text-base font-semibold text-text-primary">
          Registro não encontrado no Campus Serra
        </p>
        <p class="text-sm text-text-secondary">
          Este item pode não existir, pertencer a outro campus ou estar protegido por sigilo.
        </p>
        <RouterLink
          :to="parentInfo.to"
          class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)]"
        >
          <ArrowLeft class="h-3.5 w-3.5" />
          Voltar para {{ parentInfo.label }}
        </RouterLink>
      </div>

      <!-- Erro genérico -->
      <div
        v-else-if="error"
        role="alert"
        class="flex items-center justify-between gap-3 rounded-xl border border-red-300/70 bg-red-50/75 px-4 py-3 text-sm text-red-900 dark:border-red-500/40 dark:bg-red-950/35 dark:text-red-200"
      >
        <div class="flex items-center gap-2">
          <AlertCircle class="h-4.5 w-4.5 shrink-0" />
          <span>{{ error }}</span>
        </div>
        <button type="button" class="text-xs font-semibold underline" @click="load">Tentar novamente</button>
      </div>

      <!-- Conteúdo do Detalhe -->
      <template v-else-if="data">
        <!-- Cabeçalho da Ficha -->
        <header
          data-testid="detalhe-cabecalho"
          class="rounded-2xl border border-border-subtle bg-surface p-5 shadow-xs space-y-3"
        >
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="space-y-1">
              <div class="flex flex-wrap items-center gap-2 text-xs font-semibold uppercase tracking-wider text-accent">
                <component :is="parentInfo.icon" class="h-4 w-4" />
                <span>{{ parentInfo.label }}</span>
                <span v-if="d.sigla" class="rounded bg-surface-elevated px-1.5 py-0.5 text-text-secondary">{{ d.sigla }}</span>
                <span v-if="d.bolsista_pq" class="rounded-full bg-accent/12 px-2 py-0.5 text-accent">
                  Bolsista {{ d.categoria_pq || 'PQ' }}
                </span>
              </div>
              <h1 class="text-2xl font-bold tracking-tight text-text-primary">
                {{ titleText }}
              </h1>
            </div>

            <div class="flex flex-wrap items-center gap-2">
              <a
                v-if="d.lattes_url"
                :href="d.lattes_url"
                target="_blank"
                rel="noopener noreferrer"
                data-testid="detalhe-link-lattes"
                class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)]"
                @click.prevent="openExternalUrl(d.lattes_url, $event.currentTarget as HTMLElement)"
              >
                Currículo Lattes
                <ExternalLink class="h-3.5 w-3.5" />
              </a>
              <a
                v-if="d.url_cnpq"
                :href="d.url_cnpq"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)]"
                @click.prevent="openExternalUrl(d.url_cnpq, $event.currentTarget as HTMLElement)"
              >
                Espelho CNPq
                <ExternalLink class="h-3.5 w-3.5" />
              </a>
              <a
                v-if="d.doi_url"
                :href="d.doi_url"
                target="_blank"
                rel="noopener noreferrer"
                data-testid="detalhe-link-doi"
                class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)]"
                @click.prevent="openExternalUrl(d.doi_url, $event.currentTarget as HTMLElement)"
              >
                Abrir DOI
                <ExternalLink class="h-3.5 w-3.5" />
              </a>
              <a
                v-if="d.url_detalhe"
                :href="d.url_detalhe"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-[var(--brand-dark)]"
                @click.prevent="openExternalUrl(d.url_detalhe, $event.currentTarget as HTMLElement)"
              >
                Página oficial da ação
                <ExternalLink class="h-3.5 w-3.5" />
              </a>
              <RouterLink
                :to="parentInfo.to"
                class="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle px-3 py-2 text-xs font-medium text-text-secondary hover:bg-surface-elevated hover:text-text-primary"
              >
                <ArrowLeft class="h-3.5 w-3.5" />
                Voltar
              </RouterLink>
            </div>
          </div>

          <!-- Metadados rápidos por tipo -->
          <div v-if="tipo === 'pesquisador'" class="space-y-2 text-sm text-text-secondary">
            <p>
              <strong class="text-text-primary">{{ d.titulacao || 'Titulação não informada' }}</strong>
              <span v-if="d.data_atualizacao_cv"> · CV atualizado em {{ formatDateValue(d.data_atualizacao_cv) }}</span>
            </p>
            <p v-if="!d.tem_lattes" class="inline-flex items-center gap-1.5 text-xs text-text-secondary">
              <Info class="h-3.5 w-3.5" />
              Currículo Lattes não vinculado à base local; ficha montada a partir dos registros institucionais.
            </p>
          </div>

          <div v-else-if="tipo === 'estudante'" class="flex flex-wrap gap-2 text-xs text-text-secondary">
            <span v-for="c in d.cursos || []" :key="c" class="rounded-full bg-surface-elevated px-2.5 py-1 font-medium text-text-primary">{{ c }}</span>
            <span v-for="n in d.niveis || []" :key="n" class="rounded-full bg-accent/10 px-2.5 py-1 font-medium text-accent">{{ n }}</span>
          </div>

          <div v-else-if="tipo === 'grupo'" class="flex flex-wrap gap-x-5 gap-y-1 text-xs text-text-secondary">
            <span v-if="d.situacao">Situação: <strong class="text-text-primary">{{ d.situacao }}</strong></span>
            <span v-if="d.ano_formacao">Formação: <strong class="text-text-primary">{{ d.ano_formacao }}</strong></span>
            <span v-if="d.grande_area">Grande área: <strong class="text-text-primary">{{ d.grande_area }}</strong></span>
            <span v-if="d.area_conhecimento">Área: <strong class="text-text-primary">{{ d.area_conhecimento }}</strong></span>
          </div>

          <div v-else-if="tipo === 'projeto'" class="flex flex-wrap gap-x-5 gap-y-1 text-xs text-text-secondary">
            <span v-if="d.natureza">Natureza: <strong class="text-text-primary">{{ d.natureza }}</strong></span>
            <span v-if="d.parecer">Parecer: <strong class="text-text-primary">{{ d.parecer }}</strong></span>
            <span v-if="d.ano_inicio">Período: <strong class="text-text-primary">{{ d.data_inicio ? formatDateValue(d.data_inicio) : d.ano_inicio }} – {{ d.data_fim ? formatDateValue(d.data_fim) : (d.ano_fim || 'em andamento') }}</strong></span>
            <span v-if="d.grande_area">Grande área: <strong class="text-text-primary">{{ d.grande_area }}</strong></span>
          </div>

          <div v-else-if="tipo === 'bolsa'" class="flex flex-wrap gap-x-5 gap-y-1 text-xs text-text-secondary">
            <span v-if="d.programa">Programa: <strong class="text-text-primary">{{ d.programa }}</strong></span>
            <span v-if="d.modalidade">Modalidade: <strong class="text-text-primary">{{ d.modalidade }}</strong></span>
            <span v-if="d.agencia">Agência: <strong class="text-text-primary">{{ d.agencia }}</strong></span>
            <span v-if="d.ano">Ano: <strong class="text-text-primary">{{ d.ano }}</strong></span>
            <span v-if="d.titulo_edital">Edital: <strong class="text-text-primary">{{ d.titulo_edital }}</strong></span>
          </div>

          <div v-else-if="tipo === 'producao'" class="flex flex-wrap gap-x-5 gap-y-1 text-xs text-text-secondary">
            <span v-if="d.tipo_macro">Tipo: <strong class="text-text-primary">{{ d.tipo_macro }}</strong></span>
            <span v-if="d.subtipo">Subtipo: <strong class="text-text-primary">{{ d.subtipo }}</strong></span>
            <span v-if="d.ano">Ano: <strong class="text-text-primary">{{ d.ano }}</strong></span>
            <span v-if="d.veiculo">Veículo: <strong class="text-text-primary">{{ d.veiculo }}</strong></span>
            <span v-if="d.issn_isbn">ISSN/ISBN: <strong class="text-text-primary">{{ d.issn_isbn }}</strong></span>
          </div>

          <div v-else-if="tipo === 'extensao'" class="flex flex-wrap gap-x-5 gap-y-1 text-xs text-text-secondary">
            <span v-if="d.tipo_acao">Tipo: <strong class="text-text-primary">{{ d.tipo_acao }}</strong></span>
            <span v-if="d.natureza">Natureza: <strong class="text-text-primary">{{ d.natureza }}</strong></span>
            <span v-if="d.ano_cadastro">Cadastro: <strong class="text-text-primary">{{ d.data_cadastro ? formatDateValue(d.data_cadastro) : d.ano_cadastro }}</strong></span>
            <span v-if="d.processo">Processo: <strong class="text-text-primary">{{ d.processo }}</strong></span>
            <span v-if="d.orgao_fomento">Fomento: <strong class="text-text-primary">{{ d.orgao_fomento }}</strong></span>
            <span>Relatório aprovado: <strong class="text-text-primary">{{ d.relatorio_aprovado ? 'Sim' : 'Pendente' }}</strong></span>
          </div>
        </header>

        <!-- ==================== PESQUISADOR ==================== -->
        <template v-if="tipo === 'pesquisador'">
          <div class="grid gap-3 grid-cols-2 sm:grid-cols-5">
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.projetos) }}</p>
              <p class="text-xs text-text-secondary">Projetos</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.orientacoes) }}</p>
              <p class="text-xs text-text-secondary">Orientações</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.producoes) }}</p>
              <p class="text-xs text-text-secondary">Obras únicas</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.grupos) }}</p>
              <p class="text-xs text-text-secondary">Grupos CNPq</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.extensao) }}</p>
              <p class="text-xs text-text-secondary">Extensão</p>
            </div>
          </div>

          <section v-if="(d.linhas_pesquisa || []).length || (d.areas_atuacao || []).length || (d.formacoes || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-4">
            <div v-if="(d.linhas_pesquisa || []).length">
              <h2 class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Linhas de Pesquisa</h2>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <span v-for="l in d.linhas_pesquisa" :key="l" class="rounded-full bg-surface-elevated px-2.5 py-1 text-xs text-text-primary">{{ l }}</span>
              </div>
            </div>
            <div v-if="(d.areas_atuacao || []).length">
              <h2 class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Áreas de Atuação</h2>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <span v-for="a in d.areas_atuacao" :key="a" class="rounded-full bg-accent/10 px-2.5 py-1 text-xs text-accent">{{ a }}</span>
              </div>
            </div>
            <div v-if="(d.formacoes || []).length">
              <h2 class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Formação Acadêmica</h2>
              <ul class="mt-1.5 list-disc pl-5 text-xs text-text-secondary space-y-1">
                <li v-for="f in d.formacoes" :key="f">{{ f }}</li>
              </ul>
            </div>
          </section>

          <div class="grid gap-4 md:grid-cols-2">
            <!-- Coautores frequentes -->
            <section v-if="(d.coautores || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
              <h2 class="text-sm font-semibold text-text-primary">Coautores Frequentes</h2>
              <ul class="divide-y divide-border-subtle/70 text-sm">
                <li v-for="(c, idx) in d.coautores" :key="idx" class="flex items-center justify-between py-2">
                  <RouterLink v-if="c.id" :to="`/inicio/pesquisadores/${c.id}`" class="font-medium text-accent hover:underline">
                    {{ c.nome }}
                  </RouterLink>
                  <span v-else class="text-text-primary">{{ c.nome }}</span>
                  <span class="text-xs text-text-secondary tabular-nums">{{ c.qtd_obras }} obra(s)</span>
                </li>
              </ul>
            </section>

            <!-- Grupos -->
            <section v-if="(d.grupos || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
              <h2 class="text-sm font-semibold text-text-primary">Grupos de Pesquisa</h2>
              <ul class="divide-y divide-border-subtle/70 text-sm">
                <li v-for="g in d.grupos" :key="g.id" class="py-2">
                  <RouterLink :to="`/inicio/grupos/${g.id}`" class="font-medium text-accent hover:underline">
                    {{ g.nome }}
                  </RouterLink>
                  <p class="text-xs text-text-secondary">{{ g.papel || 'Membro' }} · {{ g.situacao }}</p>
                </li>
              </ul>
            </section>
          </div>

          <!-- Projetos -->
          <section v-if="(d.projetos || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Projetos Coordenados ({{ d.projetos.length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="p in d.projetos" :key="p.id" class="py-2.5">
                <RouterLink :to="`/inicio/projetos/${p.id}`" class="font-medium text-accent hover:underline">{{ p.titulo }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ p.ano_inicio || 'Sem ano' }} · {{ p.natureza || 'Pesquisa' }}</p>
              </li>
            </ul>
          </section>

          <!-- Orientações -->
          <section v-if="(d.orientacoes || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Orientações e Bolsas ({{ d.orientacoes.length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="o in d.orientacoes" :key="o.id" class="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div>
                  <RouterLink :to="`/inicio/bolsas/${o.id}`" class="font-medium text-accent hover:underline">
                    {{ o.titulo_plano || `Orientação #${o.id}` }}
                  </RouterLink>
                  <p class="text-xs text-text-secondary">
                    <RouterLink v-if="o.estudante_id" :to="`/inicio/estudantes/${o.estudante_id}`" class="hover:underline">{{ o.estudante_nome }}</RouterLink>
                    <span v-else>{{ o.estudante_nome }}</span>
                    <span v-if="o.programa"> · {{ o.programa }}</span>
                  </p>
                </div>
                <span class="text-xs text-text-secondary">{{ o.ano }}</span>
              </li>
            </ul>
          </section>

          <!-- Produções -->
          <section v-if="(d.producoes || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">
              Produções Científicas ({{ d.total_producoes }} obras únicas<template v-if="d.total_producoes > d.producoes.length"> — exibindo 50 mais recentes</template>)
            </h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="pr in d.producoes" :key="pr.id" class="py-2.5">
                <RouterLink :to="`/inicio/producoes/${pr.id}`" class="font-medium text-accent hover:underline">{{ pr.titulo }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ pr.ano || 'Sem ano' }} · {{ pr.tipo_macro }}<template v-if="pr.veiculo"> · {{ pr.veiculo }}</template></p>
              </li>
            </ul>
          </section>

          <!-- Extensão -->
          <section v-if="(d.extensao || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Ações de Extensão ({{ d.extensao.length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="e in d.extensao" :key="e.id" class="py-2.5">
                <RouterLink :to="`/inicio/extensao/acoes/${e.id}`" class="font-medium text-accent hover:underline">{{ e.titulo }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ e.ano || 'Sem ano' }} · {{ e.papel }}<template v-if="e.tipo"> · {{ e.tipo }}</template></p>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== ESTUDANTE ==================== -->
        <template v-else-if="tipo === 'estudante'">
          <section v-if="(d.orientadores || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-2">
            <h2 class="text-sm font-semibold text-text-primary">Orientadores</h2>
            <div class="flex flex-wrap gap-2">
              <template v-for="(o, idx) in d.orientadores" :key="idx">
                <RouterLink v-if="o.id" :to="`/inicio/pesquisadores/${o.id}`" class="rounded-lg border border-[var(--brand-primary)]/30 bg-[var(--accent-light)] px-3 py-1.5 text-xs font-semibold text-[var(--brand-primary)] transition-colors hover:border-[var(--brand-primary)]/65 hover:bg-[#d5e7dc] hover:text-[var(--brand-dark)] dark:border-[#68d388]/30 dark:bg-[#2B7A42]/20 dark:text-[#68d388] dark:hover:border-[#68d388]/65 dark:hover:bg-[#2B7A42]/35 dark:hover:text-[#8de0a8]">
                  {{ o.nome }}
                </RouterLink>
                <span v-else class="rounded-lg bg-surface-elevated px-3 py-1.5 text-xs text-text-primary">{{ o.nome }}</span>
              </template>
            </div>
          </section>

          <section class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Bolsas e Orientações ({{ (d.bolsas || []).length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="b in d.bolsas" :key="b.id" class="py-2.5 space-y-1">
                <RouterLink :to="`/inicio/bolsas/${b.id}`" class="font-medium text-accent hover:underline">
                  {{ b.titulo_plano || `Orientação #${b.id}` }}
                </RouterLink>
                <p class="text-xs text-text-secondary">
                  {{ b.ano || 'Sem ano' }} · {{ b.programa || 'Sem programa' }} · {{ b.modalidade }}
                  <span v-if="b.projeto_id"> · Projeto: <RouterLink :to="`/inicio/projetos/${b.projeto_id}`" class="text-accent hover:underline">{{ b.projeto_titulo }}</RouterLink></span>
                </p>
              </li>
            </ul>
          </section>

          <section v-if="(d.grupos || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Grupos de Pesquisa</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="g in d.grupos" :key="g.id" class="py-2">
                <RouterLink :to="`/inicio/grupos/${g.id}`" class="font-medium text-accent hover:underline">{{ g.nome }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ g.papel }}</p>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== GRUPO ==================== -->
        <template v-else-if="tipo === 'grupo'">
          <section v-if="(d.linhas_pesquisa || []).length || (d.instituicoes_parceiras || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-4">
            <div v-if="(d.linhas_pesquisa || []).length">
              <h2 class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Linhas de Pesquisa</h2>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <span v-for="l in d.linhas_pesquisa" :key="l" class="rounded-full bg-surface-elevated px-2.5 py-1 text-xs">{{ l }}</span>
              </div>
            </div>
            <div v-if="(d.instituicoes_parceiras || []).length">
              <h2 class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Instituições Parceiras</h2>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <span v-for="ip in d.instituicoes_parceiras" :key="ip" class="rounded-full bg-accent/10 px-2.5 py-1 text-xs text-accent">{{ ip }}</span>
              </div>
            </div>
          </section>

          <section class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Membros ({{ (d.membros || []).length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="(m, idx) in d.membros" :key="idx" class="flex flex-wrap items-center justify-between gap-2 py-2">
                <div>
                  <RouterLink v-if="m.route" :to="m.route" class="font-medium text-accent hover:underline">{{ m.nome }}</RouterLink>
                  <span v-else class="font-medium text-text-primary">{{ m.nome }}</span>
                  <span v-if="m.lider" class="ml-2 rounded-full bg-accent/12 px-2 py-0.5 text-xs font-semibold text-accent">Líder</span>
                </div>
                <span class="text-xs text-text-secondary">{{ m.papel || 'Membro' }} · {{ m.ativo ? 'Ativo' : 'Egresso' }}</span>
              </li>
            </ul>
          </section>

          <section v-if="(d.projetos || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Projetos Relacionados ({{ d.projetos.length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="p in d.projetos" :key="p.id" class="py-2">
                <RouterLink :to="`/inicio/projetos/${p.id}`" class="font-medium text-accent hover:underline">{{ p.titulo }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ p.ano_inicio || 'Sem ano' }} · {{ p.coordenador }}</p>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== PROJETO ==================== -->
        <template v-else-if="tipo === 'projeto'">
          <section class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3 text-sm">
            <div v-if="d.coordenador?.nome">
              <span class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Coordenação</span>
              <p class="mt-1">
                <RouterLink v-if="d.coordenador.id" :to="`/inicio/pesquisadores/${d.coordenador.id}`" class="font-semibold text-accent hover:underline">
                  {{ d.coordenador.nome }}
                </RouterLink>
                <span v-else class="font-semibold">{{ d.coordenador.nome }}</span>
                <span v-if="d.coordenador.titulacao" class="text-xs text-text-secondary"> · {{ d.coordenador.titulacao }}</span>
              </p>
            </div>
            <div v-if="(d.palavras_chave || []).length">
              <span class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Palavras-chave</span>
              <div class="mt-1.5 flex flex-wrap gap-1.5">
                <span v-for="k in d.palavras_chave" :key="k" class="rounded-full bg-surface-elevated px-2.5 py-0.5 text-xs">{{ k }}</span>
              </div>
            </div>
            <div v-if="(d.parceiros_demandantes || []).length">
              <span class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Parceiros Demandantes</span>
              <p class="mt-1 text-xs text-text-secondary">{{ d.parceiros_demandantes.join(' · ') }}</p>
            </div>
            <div v-if="(d.grupos_pesquisa || []).length">
              <span class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Grupos Vinculados</span>
              <p class="mt-1 text-xs text-text-secondary">{{ d.grupos_pesquisa.join(' · ') }}</p>
            </div>
          </section>

          <section v-if="(d.bolsas || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Planos de Trabalho e Bolsas ({{ d.bolsas.length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="b in d.bolsas" :key="b.id" class="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div>
                  <RouterLink :to="`/inicio/bolsas/${b.id}`" class="font-medium text-accent hover:underline">
                    {{ b.titulo_plano || `Orientação #${b.id}` }}
                  </RouterLink>
                  <p class="text-xs text-text-secondary">
                    <RouterLink v-if="b.estudante_id" :to="`/inicio/estudantes/${b.estudante_id}`" class="hover:underline">{{ b.estudante_nome }}</RouterLink>
                    <span v-else>{{ b.estudante_nome }}</span>
                    <span v-if="b.programa"> · {{ b.programa }}</span>
                  </p>
                </div>
                <span class="text-xs text-text-secondary">{{ b.ano }}</span>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== BOLSA ==================== -->
        <template v-else-if="tipo === 'bolsa'">
          <section class="rounded-2xl border border-border-subtle bg-surface p-5 grid gap-4 sm:grid-cols-2 text-sm">
            <div>
              <p class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Orientador(a)</p>
              <p class="mt-1">
                <RouterLink v-if="d.orientador?.id" :to="`/inicio/pesquisadores/${d.orientador.id}`" class="font-semibold text-accent hover:underline">
                  {{ d.orientador.nome }}
                </RouterLink>
                <span v-else>{{ d.orientador?.nome || 'Não informado' }}</span>
              </p>
            </div>
            <div>
              <p class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Estudante</p>
              <p class="mt-1">
                <RouterLink v-if="d.estudante?.id" :to="`/inicio/estudantes/${d.estudante.id}`" class="font-semibold text-accent hover:underline">
                  {{ d.estudante.nome }}
                </RouterLink>
                <span v-else>{{ d.estudante?.nome || 'Não informado' }}</span>
              </p>
              <p v-if="d.estudante?.curso" class="text-xs text-text-secondary">{{ d.estudante.curso }}</p>
            </div>
            <div v-if="d.projeto?.titulo" class="sm:col-span-2">
              <p class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Projeto Vinculado</p>
              <p class="mt-1">
                <RouterLink v-if="d.projeto.id" :to="`/inicio/projetos/${d.projeto.id}`" class="font-semibold text-accent hover:underline">
                  {{ d.projeto.titulo }}
                </RouterLink>
                <span v-else>{{ d.projeto.titulo }}</span>
              </p>
            </div>
            <div class="sm:col-span-2 rounded-xl border border-border-subtle bg-surface-elevated/50 p-3.5 space-y-1">
              <p class="text-xs font-semibold uppercase tracking-wider text-text-secondary">
                Valores Financeiros (Estimativa Calculada)
              </p>
              <p class="text-sm text-text-primary">
                Mensal estimado: <strong>{{ fmtMoney(d.valor_bolsa_mensal_estimado) }}</strong> ·
                Investimento total estimado: <strong>{{ fmtMoney(d.investimento_total_estimado) }}</strong>
              </p>
              <p class="text-xs text-text-secondary">
                Valores calculados como estimativa a partir de duração e tabela de fomento registradas na base local.
              </p>
            </div>
          </section>
        </template>

        <!-- ==================== PRODUÇÃO ==================== -->
        <template v-else-if="tipo === 'producao'">
          <section class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Autores ({{ (d.autores || []).length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="(a, idx) in d.autores" :key="idx" class="flex flex-wrap items-center justify-between gap-2 py-2">
                <div>
                  <RouterLink v-if="a.id" :to="`/inicio/pesquisadores/${a.id}`" class="font-medium text-accent hover:underline">
                    {{ a.nome }}
                  </RouterLink>
                  <span v-else class="text-text-primary">{{ a.nome }}</span>
                  <span v-if="a.campus" class="ml-2 text-xs text-text-secondary">({{ a.campus }})</span>
                </div>
                <a
                  v-if="a.lattes_url"
                  :href="a.lattes_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 text-xs text-accent hover:underline"
                  @click.prevent="openExternalUrl(a.lattes_url, $event.currentTarget as HTMLElement)"
                >
                  Lattes <ExternalLink class="h-3 w-3" />
                </a>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== ÁREA DE CONHECIMENTO (PESQUISA) ==================== -->
        <template v-else-if="tipo === 'area'">
          <div class="grid gap-3 grid-cols-2 sm:grid-cols-4">
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.pesquisadores) }}</p>
              <p class="text-xs text-text-secondary">Pesquisadores</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.grupos) }}</p>
              <p class="text-xs text-text-secondary">Grupos</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.projetos) }}</p>
              <p class="text-xs text-text-secondary">Projetos</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.bolsas) }}</p>
              <p class="text-xs text-text-secondary">Bolsas</p>
            </div>
          </div>

          <div class="grid gap-4 md:grid-cols-2">
            <section v-if="(d.lista_pesquisadores || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-2">
              <h2 class="text-sm font-semibold text-text-primary">Pesquisadores</h2>
              <ul class="divide-y divide-border-subtle/70 text-sm">
                <li v-for="p in d.lista_pesquisadores" :key="p.id" class="py-2">
                  <RouterLink :to="`/inicio/pesquisadores/${p.id}`" class="font-medium text-accent hover:underline">{{ p.nome }}</RouterLink>
                  <span v-if="p.titulacao" class="ml-2 text-xs text-text-secondary">{{ p.titulacao }}</span>
                </li>
              </ul>
            </section>

            <section v-if="(d.lista_grupos || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-2">
              <h2 class="text-sm font-semibold text-text-primary">Grupos de Pesquisa</h2>
              <ul class="divide-y divide-border-subtle/70 text-sm">
                <li v-for="g in d.lista_grupos" :key="g.id" class="py-2">
                  <RouterLink :to="`/inicio/grupos/${g.id}`" class="font-medium text-accent hover:underline">{{ g.nome }}</RouterLink>
                </li>
              </ul>
            </section>

            <section v-if="(d.lista_projetos || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-2 md:col-span-2">
              <h2 class="text-sm font-semibold text-text-primary">Projetos de Pesquisa</h2>
              <ul class="divide-y divide-border-subtle/70 text-sm">
                <li v-for="pr in d.lista_projetos" :key="pr.id" class="py-2">
                  <RouterLink :to="`/inicio/projetos/${pr.id}`" class="font-medium text-accent hover:underline">{{ pr.titulo }}</RouterLink>
                  <p class="text-xs text-text-secondary">{{ pr.ano_inicio || 'Sem ano' }} · {{ pr.coordenador }}</p>
                </li>
              </ul>
            </section>
          </div>
        </template>

        <!-- ==================== EXTENSIONISTA ==================== -->
        <template v-else-if="tipo === 'extensionista'">
          <div class="grid gap-3 grid-cols-2 sm:grid-cols-4">
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.total_acoes) }}</p>
              <p class="text-xs text-text-secondary">Ações totais</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.coordenadas) }}</p>
              <p class="text-xs text-text-secondary">Coordenadas</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.resumo?.equipe) }}</p>
              <p class="text-xs text-text-secondary">Em equipe</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ d.resumo?.periodo || '—' }}</p>
              <p class="text-xs text-text-secondary">Período</p>
            </div>
          </div>

          <section v-if="d.pesquisador_route || d.estudante_route || (d.papeis || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <div v-if="(d.papeis || []).length" class="flex flex-wrap gap-1.5">
              <span v-for="pa in d.papeis" :key="pa" class="rounded-full bg-accent/10 px-2.5 py-1 text-xs font-medium text-accent">{{ pa }}</span>
              <span v-for="v in d.vinculos || []" :key="v" class="rounded-full bg-surface-elevated px-2.5 py-1 text-xs text-text-secondary">{{ v }}</span>
            </div>
            <div v-if="d.pesquisador_route || d.estudante_route" class="flex flex-wrap gap-2 pt-1">
              <RouterLink v-if="d.pesquisador_route" :to="d.pesquisador_route" class="rounded-lg border border-border-subtle px-3 py-1.5 text-xs font-semibold text-accent hover:bg-surface-elevated">
                Ver ficha de Pesquisador
              </RouterLink>
              <RouterLink v-if="d.estudante_route" :to="d.estudante_route" class="rounded-lg border border-border-subtle px-3 py-1.5 text-xs font-semibold text-accent hover:bg-surface-elevated">
                Ver ficha de Estudante
              </RouterLink>
            </div>
          </section>

          <section class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Ações de Extensão ({{ (d.acoes || []).length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="a in d.acoes" :key="a.id" class="py-2.5">
                <RouterLink :to="`/inicio/extensao/acoes/${a.id}`" class="font-medium text-accent hover:underline">{{ a.titulo }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ a.ano || 'Sem ano' }} · {{ a.papel }}<template v-if="a.tipo"> · {{ a.tipo }}</template></p>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== TEMA DE EXTENSÃO ==================== -->
        <template v-else-if="tipo === 'tema_extensao'">
          <div class="grid gap-3 grid-cols-2 sm:grid-cols-4">
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.acoes) }}</p>
              <p class="text-xs text-text-secondary">Ações</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.publico) }}</p>
              <p class="text-xs text-text-secondary">Público atendido</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.certificados) }}</p>
              <p class="text-xs text-text-secondary">Certificados</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.equipe) }}</p>
              <p class="text-xs text-text-secondary">Equipe distinta</p>
            </div>
          </div>

          <section class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Ações neste tema ({{ (d.lista_acoes || []).length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="a in d.lista_acoes" :key="a.id" class="py-2.5">
                <RouterLink :to="`/inicio/extensao/acoes/${a.id}`" class="font-medium text-accent hover:underline">{{ a.titulo }}</RouterLink>
                <p class="text-xs text-text-secondary">{{ a.ano_cadastro || 'Sem ano' }} · {{ a.tipo || 'Ação' }}<template v-if="a.coordenador"> · {{ a.coordenador }}</template></p>
              </li>
            </ul>
          </section>
        </template>

        <!-- ==================== EXTENSÃO ==================== -->
        <template v-else-if="tipo === 'extensao'">
          <div class="grid gap-3 grid-cols-2 sm:grid-cols-4">
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.kpis?.publico_distinto) }}</p>
              <p class="text-xs text-text-secondary">Público distinto</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.kpis?.participacoes) }}</p>
              <p class="text-xs text-text-secondary">Participações</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.kpis?.certificados) }}</p>
              <p class="text-xs text-text-secondary">Certificados</p>
            </div>
            <div class="rounded-xl border border-border-subtle bg-surface p-3.5 text-center">
              <p class="text-xl font-bold tabular-nums">{{ fmtInt(d.kpis?.carga_horaria) }} h</p>
              <p class="text-xs text-text-secondary">Carga horária</p>
            </div>
          </div>

          <section v-if="d.coordenador?.nome" class="rounded-2xl border border-border-subtle bg-surface p-5 text-sm">
            <p class="text-xs font-semibold uppercase tracking-wider text-text-secondary">Coordenação</p>
            <p class="mt-1">
              <RouterLink
                v-if="d.coordenador.route || d.coordenador.id"
                :to="d.coordenador.route || `/inicio/pesquisadores/${d.coordenador.id}`"
                class="font-semibold text-accent hover:underline"
              >
                {{ d.coordenador.nome }}
              </RouterLink>
              <span v-else class="font-semibold">{{ d.coordenador.nome }}</span>
            </p>
          </section>

          <section v-if="(d.equipe || []).length" class="rounded-2xl border border-border-subtle bg-surface p-5 space-y-3">
            <h2 class="text-sm font-semibold text-text-primary">Equipe de Execução ({{ d.equipe.length }})</h2>
            <ul class="divide-y divide-border-subtle/70 text-sm">
              <li v-for="(m, idx) in d.equipe" :key="idx" class="flex flex-wrap items-center justify-between gap-2 py-2">
                <RouterLink v-if="m.route" :to="m.route" class="font-medium text-accent hover:underline">{{ m.nome }}</RouterLink>
                <span v-else class="font-medium text-text-primary">{{ m.nome }}</span>
                <span class="text-xs text-text-secondary">{{ m.papeis || 'Membro' }}<template v-if="m.vinculo"> · {{ m.vinculo }}</template></span>
              </li>
            </ul>
          </section>
        </template>
      </template>
    </div>
  </div>
</template>
