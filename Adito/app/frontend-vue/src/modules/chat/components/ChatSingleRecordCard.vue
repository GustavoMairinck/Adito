<script setup lang="ts">
import { computed } from 'vue'
import { ExternalLink } from 'lucide-vue-next'
import type { FieldFormat } from '@/modules/chat/types'
import { formatFieldValue } from '@/modules/chat/utils/format'
import { columnLabel } from '@/common/utils/friendlyNames'
import { openExternalUrl } from '@/common/utils/externalUrl'

/** Ficha vertical estruturada para respostas de 1 linha × múltiplas colunas (ex.: currículo, detalhe de projeto/grupo). */
const props = withDefaults(defineProps<{
  row: Record<string, any>
  fieldFormats?: Record<string, FieldFormat | string>
}>(), {
  fieldFormats: () => ({}),
})

const isEmpty = (value: unknown) => value === null || value === undefined || String(value).trim() === ''
const isUrl = (value: unknown) => typeof value === 'string' && /^https?:\/\/\S+$/i.test(value.trim())

const HEADLINE_KEY_RE = /^(pesquisador|nome(?:_|$)|titulo(?:_|$)|projeto$|grupo$|acao$|categoria$)/i
const SUMMARY_KEY_RE = /^(titulacao|campus|origem_registro|bolsa_produtividade|categoria_bolsa_produtividade|data_atualizacao_cv|situacao|situacao_grupo|natureza|natureza_projeto|modalidade)$/i

const FORMATION_PREFIX_LABELS: Record<string, string> = {
  APERFEICOAMENTO: 'Aperfeiçoamento',
  CURSO_TECNICO: 'Curso Técnico',
  CURSO_TECNICO_PROFISSIONALIZANTE: 'Curso Técnico Profissionalizante',
  DOUTORADO: 'Doutorado',
  ENSINO_FUNDAMENTAL: 'Ensino Fundamental',
  ENSINO_MEDIO: 'Ensino Médio',
  ESPECIALIZACAO: 'Especialização',
  GRADUACAO: 'Graduação',
  LIVRE_DOCENCIA: 'Livre-docência',
  MESTRADO: 'Mestrado',
  MESTRADO_PROFISSIONAL: 'Mestrado Profissional',
  POS_DOUTORADO: 'Pós-Doutorado',
  'POS-DOUTORADO': 'Pós-Doutorado',
  RESIDENCIA_MEDICA: 'Residência Médica',
}

function normalizeUpperKey(text: string): string {
  return text
    .trim()
    .toUpperCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/\s+/g, '_')
}

function splitLabeledItem(raw: string): { prefix: string | null; body: string } {
  const colonIndex = raw.indexOf(':')
  if (colonIndex <= 0) return { prefix: null, body: raw }
  const left = raw.slice(0, colonIndex).trim()
  const right = raw.slice(colonIndex + 1).trim()
  if (!right) return { prefix: null, body: raw }
  const norm = normalizeUpperKey(left)
  if (FORMATION_PREFIX_LABELS[norm]) {
    return { prefix: FORMATION_PREFIX_LABELS[norm], body: right }
  }
  // Fallback genérico para qualquer rótulo técnico em CAIXA_ALTA (com ou sem underscores)
  if (left.length >= 2 && left.length <= 60 && left === left.toUpperCase() && /^[A-Z0-9À-Ü_\-\s]+$/.test(left) && /[A-ZÀ-Ü]/.test(left)) {
    const nice = columnLabel(left.toLowerCase().replace(/[\s-]+/g, '_'))
    return { prefix: nice, body: right }
  }
  return { prefix: null, body: raw }
}

const columns = computed(() => Object.keys(props.row || {}))

// Se ambos `categoria_bolsa_produtividade` e `bolsa_produtividade` estiverem presentes,
// omite o redundante `categoria_bolsa_produtividade` para não duplicar "Sem Bolsa" / "Sem Bolsa de Produtividade".
const effectiveColumns = computed(() => {
  const lowerSet = new Set(columns.value.map((c) => c.toLowerCase()))
  const hasDetailedBolsa =
    lowerSet.has('bolsa_produtividade') && !isEmpty(props.row.bolsa_produtividade)
  return columns.value.filter((key) => {
    if (key.toLowerCase() === 'categoria_bolsa_produtividade' && hasDetailedBolsa) return false
    return true
  })
})

const headlineKey = computed(() => {
  const byName = effectiveColumns.value.find(
    (key) => HEADLINE_KEY_RE.test(key) && !isEmpty(props.row[key]) && !isUrl(props.row[key]),
  )
  if (byName) return byName
  return effectiveColumns.value.find((key) => !isEmpty(props.row[key]) && !isUrl(props.row[key])) ?? null
})

const urlEntries = computed(() => {
  return effectiveColumns.value
    .filter((key) => isUrl(props.row[key]))
    .map((key) => {
      const url = String(props.row[key]).trim()
      const label = /lattes/i.test(key) || /lattes\.cnpq\.br/i.test(url) ? 'Abrir Currículo Lattes' : columnLabel(key)
      return { key, url, label }
    })
})

const summaryFields = computed(() => {
  const urls = new Set(urlEntries.value.map((u) => u.key))
  return effectiveColumns.value
    .filter((key) => key !== headlineKey.value && !urls.has(key) && SUMMARY_KEY_RE.test(key))
    .map((key) => {
      const raw = props.row[key]
      const empty = isEmpty(raw)
      return {
        key,
        label: columnLabel(key),
        formatted: formatFieldValue(props.fieldFormats, key, raw),
        empty,
        emphasize: key.toLowerCase() === 'titulacao' || key.toLowerCase() === 'campus',
      }
    })
})

interface ListEntry {
  prefix: string | null
  body: string
}

interface DetailField {
  key: string
  label: string
  formatted: string
  empty: boolean
  kind: 'text' | 'chips' | 'list'
  items: ListEntry[]
  wide: boolean
  muted: boolean
}

const MUTED_VALUE_RE = /^sem\s+.+\s+informad[ao]$/i

const detailFields = computed<DetailField[]>(() => {
  const used = new Set<string>([
    ...(headlineKey.value ? [headlineKey.value] : []),
    ...urlEntries.value.map((u) => u.key),
    ...summaryFields.value.map((s) => s.key),
  ])

  const fields: DetailField[] = []
  for (const key of effectiveColumns.value) {
    if (used.has(key)) continue
    const raw = props.row[key]
    const empty = isEmpty(raw)
    const formatted = formatFieldValue(props.fieldFormats, key, raw)

    let kind: DetailField['kind'] = 'text'
    let items: ListEntry[] = []
    if (!empty && formatted.includes(';')) {
      const parts = formatted
        .split(';')
        .map((part) => part.trim())
        .filter(Boolean)
      if (parts.length >= 2) {
        items = parts.map((part) => splitLabeledItem(part))
        const hasLabeledPrefix = items.some((entry) => entry.prefix !== null)
        const avgLen = parts.reduce((acc, item) => acc + item.length, 0) / parts.length
        kind = !hasLabeledPrefix && avgLen <= 42 ? 'chips' : 'list'
      }
    }

    const wide =
      kind === 'list'
      || (kind === 'chips' && items.length > 4)
      || formatted.length > 85
      || key.toLowerCase() === 'instituicao_vinculo'

    fields.push({
      key,
      label: columnLabel(key),
      formatted,
      empty,
      kind,
      items,
      wide,
      muted: empty || MUTED_VALUE_RE.test(formatted.trim()),
    })
  }
  return fields
})
</script>

<template>
  <div
    data-testid="chat-single-record-card"
    class="mt-3 overflow-hidden rounded-xl border border-border-subtle bg-surface/60 dark:border-white/[0.08]"
  >
    <!-- Topo da ficha: apenas o título limpo à esquerda + link externo evidente à direita -->
    <div
      v-if="headlineKey || urlEntries.length"
      class="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle bg-surface-elevated/55 px-5 py-4 dark:border-white/[0.06]"
    >
      <h3
        v-if="headlineKey"
        class="text-base sm:text-lg font-semibold tracking-tight text-text-primary break-words"
      >
        {{ formatFieldValue(fieldFormats, headlineKey, row[headlineKey]) }}
      </h3>

      <div v-if="urlEntries.length" class="flex flex-wrap items-center gap-2 shrink-0">
        <a
          v-for="link in urlEntries"
          :key="link.key"
          :href="link.url"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-1.5 rounded-lg bg-[var(--brand-primary)] px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition-colors hover:bg-[var(--brand-dark)] dark:hover:bg-[#1E5E3A]"
          @click.prevent="openExternalUrl(link.url, $event.currentTarget as HTMLElement)"
        >
          <span>{{ link.label }}</span>
          <ExternalLink class="h-3.5 w-3.5" aria-hidden="true" />
        </a>
      </div>
    </div>

    <!-- Faixa responsiva de metadados principais (cada item ocupa o espaço natural com distância uniforme) -->
    <dl
      v-if="summaryFields.length"
      class="flex flex-wrap items-start gap-x-10 gap-y-3.5 border-b border-border-subtle bg-surface/40 px-5 py-3.5 dark:border-white/[0.06]"
    >
      <div v-for="item in summaryFields" :key="item.key" class="min-w-0 max-w-[28rem] space-y-0.5">
        <dt class="text-xs font-medium text-text-muted">
          {{ item.label }}
        </dt>
        <dd
          :class="[
            'text-sm leading-snug break-words tabular-nums',
            item.empty ? 'text-text-muted' : (item.emphasize ? 'font-semibold text-text-primary' : 'text-text-primary'),
          ]"
        >
          {{ item.formatted }}
        </dd>
      </div>
    </dl>

    <!-- Detalhes completos -->
    <dl
      v-if="detailFields.length"
      class="grid grid-cols-1 gap-5 p-5 md:grid-cols-2"
    >
      <div
        v-for="field in detailFields"
        :key="field.key"
        :class="['min-w-0 space-y-1.5', field.wide ? 'md:col-span-2' : '']"
      >
        <dt class="text-[0.6875rem] font-semibold uppercase tracking-[0.08em] text-text-muted">
          {{ field.label }}
        </dt>

        <dd :class="['text-sm leading-relaxed', field.muted ? 'text-text-muted' : 'text-text-primary']">
          <span v-if="field.empty">—</span>

          <div v-else-if="field.kind === 'chips'" class="flex flex-wrap gap-1.5">
            <span
              v-for="(item, idx) in field.items"
              :key="`${field.key}-${idx}`"
              class="inline-flex items-center rounded-md border border-border-subtle bg-surface-elevated/65 px-2.5 py-1 text-xs text-text-primary dark:border-white/10"
            >
              {{ item.prefix ? `${item.prefix}: ${item.body}` : item.body }}
            </span>
          </div>

          <ul
            v-else-if="field.kind === 'list'"
            :class="[
              'space-y-1.5 text-sm text-text-primary',
              field.items.some((item) => item.prefix) ? 'list-none pl-0' : 'list-disc pl-4',
            ]"
          >
            <li v-for="(item, idx) in field.items" :key="`${field.key}-${idx}`" class="break-words">
              <strong v-if="item.prefix" class="font-semibold text-text-primary">{{ item.prefix }}:</strong>{{ item.prefix ? ' ' : '' }}{{ item.body }}
            </li>
          </ul>

          <span v-else class="break-words">{{ field.formatted }}</span>
        </dd>
      </div>
    </dl>
  </div>
</template>
