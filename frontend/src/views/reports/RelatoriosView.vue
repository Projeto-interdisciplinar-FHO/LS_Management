<template>
  <AppShell>
    <div class="page page--wide relatorios-page">
      <PageHeader
        titulo="Relatórios"
        descricao="Gere relatórios visuais e textuais por animal ou do rebanho inteiro, prontos para exportar."
        voltar-rotulo="Painel"
        voltar-para="/dashboard-adm"
      >
        <template #acoes>
          <button
            type="button"
            class="btn"
            @click="abrirModalEstabulos"
          >
            <AppIcon name="barn" :size="15" />
            Exportar estábulos
          </button>
          <button
            v-if="selectedAnimalId && !loading"
            type="button"
            class="btn"
            @click="copiarResumoTexto"
          >
            <AppIcon name="clipboard" :size="15" />
            Copiar texto
          </button>
          <button
            v-if="selectedAnimalId && !loading"
            type="button"
            class="btn btn--primary"
            @click="showExportModal = true"
          >
            <AppIcon name="download" :size="15" />
            Exportar relatório
          </button>
        </template>
      </PageHeader>

      <section class="card relatorio-selector-card" aria-label="Seleção de escopo do relatório">
        <div class="card__body relatorio-selector">
          <div class="field relatorio-selector__field">
            <label class="field__label" for="escopo">Escopo do relatório</label>
            <select id="escopo" v-model="selectedAnimalId" class="select" @change="handleSelectionChange">
              <option value="" disabled>Selecione o rebanho, um estábulo ou um animal específico...</option>
              <option value="all">Rebanho inteiro — todos os animais ({{ animalsList.length }})</option>
              <optgroup v-if="quadrantsList.length" label="Por estábulo">
                <option v-for="q in quadrantsList" :key="`q-${q.id}`" :value="`estabulo:${q.id}`">
                  {{ q.name || `Estábulo ${q.id}` }} ({{ animaisDoEstabulo(q.id).length }}/{{ q.max_animals || '—' }} cabeças)
                </option>
              </optgroup>
              <optgroup label="Por animal">
                <option v-for="animal in animalsList" :key="animal.id" :value="String(animal.id)">
                  #{{ animal.register_number }} — {{ animal.name || 'Sem nome' }}
                </option>
              </optgroup>
            </select>
          </div>
          <div v-if="animalSelecionado" class="relatorio-selector__badges">
            <span class="badge badge--ok">
              <span class="badge__dot"></span>
              {{ rotuloSituacao(animalSelecionado.status) }}
            </span>
            <span class="badge">{{ nomeRaca(animalSelecionado.breed) }}</span>
            <span class="badge badge--info">ECC: {{ Number(animalSelecionado.score || 0).toFixed(1) }}</span>
          </div>
          <div v-else-if="estabuloSelecionado" class="relatorio-selector__badges">
            <span class="badge badge--ok">
              <span class="badge__dot"></span>
              {{ animaisNoEscopo.length }} / {{ estabuloSelecionado.max_animals || '—' }} cabeças
            </span>
            <span v-if="estabuloSelecionado.area" class="badge">{{ fmt(estabuloSelecionado.area) }} m²</span>
            <span v-if="estabuloSelecionado.description" class="badge badge--info">{{ estabuloSelecionado.description }}</span>
          </div>
        </div>
      </section>

      <div v-if="!selectedAnimalId" class="card">
        <div class="empty">
          <AppIcon name="chart" :size="32" />
          <p class="empty__title">Nenhum escopo selecionado</p>
          <p class="empty__desc">
            Escolha um animal específico ou o rebanho inteiro acima para gerar os gráficos em pizza, o resumo em texto e o documento para exportação.
          </p>
        </div>
      </div>

      <div v-else-if="loading" class="card">
        <div class="skeleton-table" role="status" aria-busy="true">
          <span class="visually-hidden">Carregando dados do relatório...</span>
          <div v-for="n in 4" :key="n" class="skeleton-table__row" aria-hidden="true">
            <span class="skeleton skeleton-line skeleton-line--sm"></span>
            <span class="skeleton skeleton-line"></span>
            <span class="skeleton skeleton-line skeleton-line--sm"></span>
            <span class="skeleton skeleton-line skeleton-line--pill"></span>
            <span class="skeleton skeleton-line skeleton-line--sm"></span>
          </div>
        </div>
      </div>

      <div v-else class="stack-24">
        <!-- KPIs -->
        <section class="relatorio-kpis" aria-label="Indicadores do escopo">
          <article class="relatorio-kpi">
            <span class="relatorio-kpi__icon relatorio-kpi__icon--accent"><AppIcon name="scale" :size="18" /></span>
            <div>
              <small>{{ ehGrupo ? (ehEstabulo ? 'Pesagens no estábulo' : 'Pesagens no rebanho') : 'Último peso' }}</small>
              <strong>{{ ehGrupo ? weightHistory.length : `${weightLabel} kg` }}</strong>
              <span>{{ ehGrupo ? `${animaisNoEscopo.length} animal(is) no escopo` : `${weightHistory.length} pesagem(ns)` }}</span>
            </div>
          </article>

          <article class="relatorio-kpi">
            <span class="relatorio-kpi__icon relatorio-kpi__icon--info"><AppIcon name="milk" :size="18" /></span>
            <div>
              <small>Ordenhas</small>
              <strong>{{ totalLitros > 0 ? `${fmt(totalLitros)} L` : '0 L' }}</strong>
              <span>{{ milkCount }} coleta(s) · média {{ fmt(mediaLitros) }} L</span>
            </div>
          </article>

          <article class="relatorio-kpi">
            <span class="relatorio-kpi__icon relatorio-kpi__icon--warn"><AppIcon name="syringe" :size="18" /></span>
            <div>
              <small>Vacinações</small>
              <strong>{{ vaccineCount }}</strong>
              <span>{{ resumoSanitario.atrasadas }} atrasada(s) · {{ resumoSanitario.emDia }} em dia</span>
            </div>
          </article>

          <article class="relatorio-kpi">
            <span class="relatorio-kpi__icon relatorio-kpi__icon--danger"><AppIcon name="stethoscope" :size="18" /></span>
            <div>
              <small>Veterinário</small>
              <strong>{{ vetHistory.length }}</strong>
              <span>Atendimento(s) clínico(s)</span>
            </div>
          </article>
        </section>

        <!-- GRÁFICOS EM PIZZA -->
        <section class="grid grid--2" aria-label="Gráficos em pizza do relatório">
          <article class="card">
            <header class="card__head">
              <div>
                <h2 class="card__title">Distribuição de registros</h2>
                <p class="card__desc">Proporção de atividades lançadas no escopo selecionado.</p>
              </div>
              <span class="badge">{{ totalEventos }} registro(s)</span>
            </header>
            <div v-if="totalEventos === 0" class="empty">
              <AppIcon name="chart" :size="28" />
              <p class="empty__desc">Ainda não há registros de manejo lançados para este escopo.</p>
            </div>
            <div v-else class="card__body relatorio-pie-wrap">
              <Doughnut
                :key="`pie-eventos-${selectedAnimalId}-${totalEventos}`"
                :data="pieEventosData"
                :options="pieOptions"
                aria-label="Gráfico em pizza da distribuição de registros"
              />
            </div>
          </article>

          <article class="card">
            <header class="card__head">
              <div>
                <h2 class="card__title">{{ ehGrupo ? (ehEstabulo ? 'Situação no estábulo' : 'Situação do rebanho') : 'Situação sanitária (vacinas)' }}</h2>
                <p class="card__desc">
                  {{ ehGrupo ? 'Distribuição dos animais por status atual.' : 'Status das doses e reforços vacinais do animal.' }}
                </p>
              </div>
              <span class="badge">{{ ehGrupo ? `${animaisNoEscopo.length} animais` : `${vaccineHistory.length} dose(s)` }}</span>
            </header>
            <div v-if="!ehGrupo && vaccineHistory.length === 0" class="empty">
              <AppIcon name="syringe" :size="28" />
              <p class="empty__desc">Nenhuma vacinação registrada para este animal.</p>
            </div>
            <div v-else-if="ehGrupo && animaisNoEscopo.length === 0" class="empty">
              <AppIcon name="animal" :size="28" />
              <p class="empty__desc">Nenhum animal alocado neste escopo.</p>
            </div>
            <div v-else class="card__body relatorio-pie-wrap">
              <Doughnut
                :key="`pie-status-${selectedAnimalId}-${vaccineHistory.length}-${animaisNoEscopo.length}`"
                :data="pieStatusData"
                :options="pieOptions"
                :aria-label="ehGrupo ? 'Gráfico em pizza da situação dos animais' : 'Gráfico em pizza da situação sanitária'"
              />
            </div>
          </article>
        </section>

        <!-- BLOCO DE TEXTO COM OS DADOS DO ANIMAL / ESCOPO -->
        <section class="card">
          <header class="card__head">
            <div>
              <h2 class="card__title">Resumo textual do relatório</h2>
              <p class="card__desc">Texto consolidado pronto para copiar, enviar por mensagem ou arquivar.</p>
            </div>
            <div class="row">
              <button type="button" class="btn btn--sm" @click="copiarResumoTexto">
                <AppIcon name="clipboard" :size="14" />
                Copiar texto
              </button>
              <button type="button" class="btn btn--sm" @click="exportarFormato('txt')">
                <AppIcon name="download" :size="14" />
                Baixar .txt
              </button>
            </div>
          </header>
          <div class="card__body">
            <pre class="relatorio-texto">{{ textoRelatorio }}</pre>
          </div>
        </section>

        <!-- EVOLUÇÃO DE PESO (para animal específico) -->
        <section v-if="!ehGrupo" class="card">
          <header class="card__head">
            <div>
              <h2 class="card__title">Evolução de peso</h2>
              <p class="card__desc">Pesagens na ordem em que foram lançadas.</p>
            </div>
            <span v-if="serieDePeso.length" class="badge">{{ serieDePeso.length }} pontos</span>
          </header>

          <div v-if="serieDePeso.length < 2" class="empty">
            <AppIcon name="chart" :size="28" />
            <p class="empty__desc">São necessárias ao menos duas pesagens para desenhar a curva de evolução.</p>
          </div>

          <div v-else class="card__body">
            <div class="relatorio-chart-wrap">
              <Line
                :key="`relatorio-peso-${selectedAnimalId}-${serieDePeso.length}`"
                :data="chartData"
                :options="chartOptions"
                :aria-label="descricaoGrafico"
              />
            </div>
          </div>
        </section>

        <!-- ÚLTIMOS REGISTROS SANITÁRIOS -->
        <section class="card">
          <header class="card__head">
            <h2 class="card__title">Últimos registros sanitários</h2>
            <span class="badge">{{ vaccineHistory.length }}</span>
          </header>

          <div v-if="vaccineHistory.length === 0" class="empty">
            <AppIcon name="syringe" :size="28" />
            <p class="empty__desc">Nenhuma vacinação registrada neste escopo.</p>
          </div>

          <div v-else class="table-wrap">
            <table class="table table--responsive">
              <thead>
                <tr>
                  <th>Data</th>
                  <th>Vacina</th>
                  <th>Animal</th>
                  <th>Próxima dose</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(registro, i) in vacinasRecentes" :key="registro.id || i">
                  <td data-label="Data" class="mono nowrap">{{ formatarData(normalizeDate(registro)) }}</td>
                  <td data-label="Vacina" class="cell-strong truncate" :title="registro.vaccine_name || registro.name || '—'">
                    {{ registro.vaccine_name || registro.name || '—' }}
                  </td>
                  <td data-label="Animal" class="mono truncate" :title="registro.animal_name || (registro.animal_id ? `#${registro.animal_id}` : '—')">
                    {{ registro.animal_name || (registro.animal_id ? `#${registro.animal_id}` : '—') }}
                  </td>
                  <td data-label="Próxima dose" class="mono nowrap">
                    {{ registro.next_vaccination_date ? formatarData(new Date(`${String(registro.next_vaccination_date).slice(0, 10)}T00:00:00`)) : '—' }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <!-- MODAL DE EXPORTAÇÃO -->
      <AppModal
        v-if="showExportModal"
        titulo="Exportar relatório"
        @fechar="showExportModal = false"
      >
        <div class="stack">
          <p class="text-muted">
            Escolha o formato para baixar o relatório completo de <strong>{{ tituloEscopo }}</strong>.
          </p>
          <div class="relatorio-export-grid">
            <button type="button" class="relatorio-export-option" @click="exportarFormato('pdf')">
              <span class="relatorio-export-badge relatorio-export-badge--pdf">PDF</span>
              <div>
                <strong>Documento visual em PDF (.pdf)</strong>
                <small>Layout executivo pronto para salvar em PDF ou imprimir.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>

            <button type="button" class="relatorio-export-option" @click="exportarFormato('doc')">
              <span class="relatorio-export-badge relatorio-export-badge--doc">DOC</span>
              <div>
                <strong>Word / Google Docs (.doc)</strong>
                <small>Relatório editável com ficha, indicadores e tabelas.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>

            <button type="button" class="relatorio-export-option" @click="exportarFormato('txt')">
              <span class="relatorio-export-badge relatorio-export-badge--txt">TXT</span>
              <div>
                <strong>Resumo em texto (.txt)</strong>
                <small>Arquivo leve com todos os dados em texto corrido.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>
          </div>
        </div>
        <template #rodape>
          <button type="button" class="btn" @click="showExportModal = false">Fechar</button>
        </template>
      </AppModal>

      <!-- MODAL DE EXPORTAÇÃO DE ESTÁBULOS -->
      <AppModal
        v-if="showStablesExportModal"
        titulo="Exportar estábulos"
        @fechar="showStablesExportModal = false"
      >
        <div class="stack">
          <div class="field">
            <label class="field__label" for="export-estabulo-select">Qual estábulo deseja exportar?</label>
            <select id="export-estabulo-select" v-model="selectedStableExportId" class="select">
              <option value="todos">Todos os estábulos ({{ quadrantsList.length }})</option>
              <option v-for="q in quadrantsList" :key="`exp-q-${q.id}`" :value="String(q.id)">
                {{ q.name || `Estábulo ${q.id}` }} — {{ animaisDoEstabulo(q.id).length }}/{{ q.max_animals || '—' }} cabeças
              </option>
            </select>
          </div>

          <div class="relatorio-stable-summary">
            <span><strong>{{ estabulosParaExportar.length }}</strong> estábulo(s)</span>
            <span><strong>{{ totalAnimaisEstabulosExport }}</strong> animal(is) alocado(s)</span>
            <span>Capacidade total: <strong>{{ capacidadeTotalEstabulosExport }}</strong> cabeças</span>
          </div>

          <div v-if="!estabulosParaExportar.length" class="empty">
            <AppIcon name="barn" :size="26" />
            <p class="empty__desc">Nenhum estábulo cadastrado para exportar.</p>
          </div>

          <div v-else class="relatorio-export-grid">
            <button type="button" class="relatorio-export-option" @click="exportarEstabulos('pdf')">
              <span class="relatorio-export-badge relatorio-export-badge--pdf">PDF</span>
              <div>
                <strong>Relatório visual em PDF (.pdf)</strong>
                <small>Layout completo com lotação, capacidade e animais de cada estábulo.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>

            <button type="button" class="relatorio-export-option" @click="exportarEstabulos('doc')">
              <span class="relatorio-export-badge relatorio-export-badge--doc">DOC</span>
              <div>
                <strong>Word / Google Docs (.doc)</strong>
                <small>Documento editável organizado por estábulo.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>

            <button type="button" class="relatorio-export-option" @click="exportarEstabulos('csv')">
              <span class="relatorio-export-badge relatorio-export-badge--csv">CSV</span>
              <div>
                <strong>Planilha Excel / CSV (.csv)</strong>
                <small>Tabela compatível com Excel com estábulos e animais alocados.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>

            <button type="button" class="relatorio-export-option" @click="exportarEstabulos('txt')">
              <span class="relatorio-export-badge relatorio-export-badge--txt">TXT</span>
              <div>
                <strong>Resumo em texto (.txt)</strong>
                <small>Texto simples pronto para compartilhar ou arquivar.</small>
              </div>
              <AppIcon name="download" :size="16" />
            </button>
          </div>
        </div>
        <template #rodape>
          <button type="button" class="btn" @click="showStablesExportModal = false">Fechar</button>
        </template>
      </AppModal>
    </div>
  </AppShell>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  ArcElement,
  CategoryScale,
  Chart as ChartJS,
  DoughnutController,
  Filler,
  Legend,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from 'chart.js'
import { Doughnut, Line } from 'vue-chartjs'
import api from '@/services/api'
import { toast } from '@/services/toast'
import AppShell from '@/components/layout/AppShell.vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import AppModal from '@/components/ui/AppModal.vue'
import PageHeader from '@/components/layout/PageHeader.vue'
import { rotuloSituacao } from '@/utils/statusUtils'
import { idRelacao, ultimaMovimentacaoPorAnimal } from '@/utils/animalMovementUtils'

ChartJS.register(
  ArcElement,
  DoughnutController,
  CategoryScale,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Filler,
  Legend,
  Tooltip,
)

const selectedAnimalId = ref('')
const animalsList = ref([])
const breedsList = ref([])
const quadrantsList = ref([])
const movementsList = ref([])
const loading = ref(false)
const showExportModal = ref(false)
const showStablesExportModal = ref(false)
const selectedStableExportId = ref('todos')

const weightLabel = ref('0.00')
const vaccineCount = ref('0')
const milkCount = ref('0')

const weightHistory = ref([])
const vaccineHistory = ref([])
const milkHistory = ref([])
const vetHistory = ref([])

const ultimaMovimentacao = computed(() => ultimaMovimentacaoPorAnimal(movementsList.value))

function animaisDoEstabulo(quadrantId) {
  const qId = String(quadrantId)
  return animalsList.value.filter((a) => {
    const mov = ultimaMovimentacao.value.get(String(a.id))
    return String(idRelacao(mov?.quadrant)) === qId
  })
}

const ehRebanho = computed(() => selectedAnimalId.value === 'all')
const ehEstabulo = computed(() => String(selectedAnimalId.value).startsWith('estabulo:'))
const ehGrupo = computed(() => ehRebanho.value || ehEstabulo.value)
const estabuloSelecionado = computed(() => {
  if (!ehEstabulo.value) return null
  const qId = String(selectedAnimalId.value).replace('estabulo:', '')
  return quadrantsList.value.find((q) => String(q.id) === qId) || null
})
const animaisNoEscopo = computed(() => {
  if (ehEstabulo.value && estabuloSelecionado.value) return animaisDoEstabulo(estabuloSelecionado.value.id)
  if (ehRebanho.value) return animalsList.value
  return animalSelecionado.value ? [animalSelecionado.value] : []
})
const animalSelecionado = computed(() =>
  ehGrupo.value ? null : (animalsList.value.find((a) => String(a.id) === String(selectedAnimalId.value)) || null)
)
const tituloEscopo = computed(() => {
  if (ehRebanho.value) return `Rebanho inteiro (${animalsList.value.length} animais)`
  if (ehEstabulo.value && estabuloSelecionado.value) {
    return `${estabuloSelecionado.value.name || `Estábulo ${estabuloSelecionado.value.id}`} (${animaisNoEscopo.value.length} animais)`
  }
  if (!animalSelecionado.value) return 'Animal'
  return `${animalSelecionado.value.name || 'Sem nome'} (#${animalSelecionado.value.register_number})`
})

const estabulosParaExportar = computed(() => {
  if (selectedStableExportId.value === 'todos') return quadrantsList.value
  return quadrantsList.value.filter((q) => String(q.id) === String(selectedStableExportId.value))
})

const totalAnimaisEstabulosExport = computed(() =>
  estabulosParaExportar.value.reduce((acc, q) => acc + animaisDoEstabulo(q.id).length, 0)
)

const capacidadeTotalEstabulosExport = computed(() =>
  estabulosParaExportar.value.reduce((acc, q) => acc + (Number(q.max_animals) || 0), 0)
)

function abrirModalEstabulos() {
  if (ehEstabulo.value && estabuloSelecionado.value) {
    selectedStableExportId.value = String(estabuloSelecionado.value.id)
  } else {
    selectedStableExportId.value = 'todos'
  }
  showStablesExportModal.value = true
}

function nomeRaca(breedRef) {
  const id = idRelacao(breedRef)
  const found = breedsList.value.find((b) => String(b.id) === String(id))
  return found ? found.name : 'Raça não informada'
}

function fmt(valor) {
  const num = Number(valor)
  if (!Number.isFinite(num)) return '0'
  return num.toLocaleString('pt-BR', { maximumFractionDigits: 1 })
}

const normalizeDate = (record) => {
  const raw = record.vaccination_date || record.date || record.date_applied || record.created_at || record.updated_at || record.production_date || record.timestamp
  return raw ? new Date(`${String(raw).slice(0, 10)}T00:00:00`) : null
}

const numericWeight = (record) => parseFloat(record.weight || record.value || record.animal_weight || 0) || 0

const dataDaPesagem = (registro) => {
  const bruto = registro.weighing_date || registro.date || registro.date_weighed || registro.created_at
  return bruto ? new Date(`${String(bruto).slice(0, 10)}T00:00:00`) : null
}

const formatarData = (data) => (data && !Number.isNaN(data.getTime()) ? data.toLocaleDateString('pt-BR') : '—')

const totalLitros = computed(() =>
  milkHistory.value.reduce(
    (soma, r) => soma + (parseFloat(r.milk_production || r.milk_quantity || r.quantity || 0) || 0),
    0
  )
)

const mediaLitros = computed(() => (milkHistory.value.length ? totalLitros.value / milkHistory.value.length : 0))

const vacinasRecentes = computed(() =>
  [...vaccineHistory.value]
    .sort((a, b) => (normalizeDate(b)?.getTime() || 0) - (normalizeDate(a)?.getTime() || 0))
    .slice(0, 10)
)

const resumoSanitario = computed(() => {
  const hoje = new Date()
  hoje.setHours(0, 0, 0, 0)
  const em7 = new Date(hoje)
  em7.setDate(em7.getDate() + 7)

  let atrasadas = 0
  let proximas = 0
  let emDia = 0
  for (const v of vaccineHistory.value) {
    if (!v.next_vaccination_date) {
      emDia += 1
      continue
    }
    const dt = new Date(`${String(v.next_vaccination_date).slice(0, 10)}T00:00:00`)
    if (dt < hoje) atrasadas += 1
    else if (dt <= em7) proximas += 1
    else emDia += 1
  }
  return { atrasadas, proximas, emDia }
})

const totalEventos = computed(() =>
  milkHistory.value.length + vaccineHistory.value.length + weightHistory.value.length + vetHistory.value.length
)

function chartColor(token) {
  return getComputedStyle(document.documentElement).getPropertyValue(token).trim()
}

/* ---------- Gráficos em Pizza (Doughnut Chart.js) ---------- */
const pieEventosData = computed(() => ({
  labels: ['Ordenhas', 'Vacinações', 'Pesagens', 'Atend. Veterinário'],
  datasets: [
    {
      data: [
        milkHistory.value.length,
        vaccineHistory.value.length,
        weightHistory.value.length,
        vetHistory.value.length,
      ],
      backgroundColor: ['#25a066', '#3b82f6', '#f59e0b', '#ef4444'],
      borderColor: chartColor('--surface') || '#ffffff',
      borderWidth: 3,
      hoverOffset: 8,
    },
  ],
}))

const pieStatusData = computed(() => {
  const surface = chartColor('--surface') || '#ffffff'
  if (ehGrupo.value) {
    const lista = animaisNoEscopo.value
    const ativos = lista.filter((a) => (a.status || 'active') === 'active').length
    const inativos = lista.filter((a) => a.status === 'inactive').length
    const vendidos = lista.filter((a) => a.status === 'sold').length
    const falecidos = lista.filter((a) => a.status === 'deceased').length
    return {
      labels: ['Ativos', 'Inativos', 'Vendidos', 'Falecidos'],
      datasets: [
        {
          data: [ativos, inativos, vendidos, falecidos],
          backgroundColor: ['#25a066', '#94a3b8', '#f59e0b', '#ef4444'],
          borderColor: surface,
          borderWidth: 3,
          hoverOffset: 8,
        },
      ],
    }
  }
  return {
    labels: ['Em dia', 'Próximos 7 dias', 'Atrasadas'],
    datasets: [
      {
        data: [
          resumoSanitario.value.emDia,
          resumoSanitario.value.proximas,
          resumoSanitario.value.atrasadas,
        ],
        backgroundColor: ['#25a066', '#f59e0b', '#ef4444'],
        borderColor: surface,
        borderWidth: 3,
        hoverOffset: 8,
      },
    ],
  }
})

const pieOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  cutout: '56%',
  plugins: {
    legend: {
      position: 'bottom',
      labels: {
        usePointStyle: true,
        pointStyle: 'circle',
        padding: 16,
        color: chartColor('--text-2') || '#525b53',
        font: { size: 12, weight: '500' },
      },
    },
    tooltip: {
      backgroundColor: 'rgba(15, 20, 17, 0.94)',
      titleColor: '#ffffff',
      bodyColor: '#e9eee9',
      cornerRadius: 10,
      padding: 12,
    },
  },
}))

/* ---------- Resumo em Texto ---------- */
const textoRelatorio = computed(() => {
  const emitidoEm = new Date().toLocaleString('pt-BR')
  if (ehGrupo.value) {
    const lista = animaisNoEscopo.value
    const ativos = lista.filter((a) => (a.status || 'active') === 'active').length
    const cabecalho = ehEstabulo.value && estabuloSelecionado.value
      ? `L.S MANAGEMENT — RELATÓRIO DO ESTÁBULO: ${estabuloSelecionado.value.name || `Estábulo ${estabuloSelecionado.value.id}`}`
      : `L.S MANAGEMENT — RELATÓRIO CONSOLIDADO DO REBANHO`
    const linhasExtra = ehEstabulo.value && estabuloSelecionado.value
      ? [
        `INSTALAÇÃO: ${estabuloSelecionado.value.description || 'Manejo geral'} | Capacidade: ${estabuloSelecionado.value.max_animals || '—'} cabeças | Área: ${estabuloSelecionado.value.area ? `${fmt(estabuloSelecionado.value.area)} m²` : '—'}`,
      ]
      : []
    return [
      cabecalho,
      `Emitido em: ${emitidoEm}`,
      `--------------------------------------------------`,
      ...linhasExtra,
      `ANIMAIS: ${lista.length} animal(is) no escopo (${ativos} ativos)`,
      `ORDENHA: ${milkHistory.value.length} coletas | Total: ${fmt(totalLitros.value)} L | Média: ${fmt(mediaLitros.value)} L/ordenha`,
      `SANIDADE: ${vaccineHistory.value.length} vacinações (${resumoSanitario.value.emDia} em dia, ${resumoSanitario.value.proximas} próximos 7 dias, ${resumoSanitario.value.atrasadas} atrasadas)`,
      `PESAGENS: ${weightHistory.value.length} registros de peso`,
      `VETERINÁRIO: ${vetHistory.value.length} atendimentos clínicos registrados`,
    ].join('\n')
  }

  const a = animalSelecionado.value
  if (!a) return ''
  const ultimoVet = vetHistory.value[0]
  return [
    `L.S MANAGEMENT — RELATÓRIO INDIVIDUAL DO ANIMAL`,
    `Emitido em: ${emitidoEm}`,
    `--------------------------------------------------`,
    `IDENTIFICAÇÃO`,
    `• Nome: ${a.name || 'Sem nome'}`,
    `• Brinco: #${a.register_number}`,
    `• Raça: ${nomeRaca(a.breed)}`,
    `• Situação: ${rotuloSituacao(a.status)}`,
    `• Escore (ECC): ${Number(a.score || 0).toFixed(1)}`,
    `• Apta para reprodução: ${a.reproductive_status ? 'Sim' : 'Não'}`,
    ``,
    `DESEMPENHO E MANEJO`,
    `• Último peso registrado: ${weightLabel.value} kg (${weightHistory.value.length} pesagem(ns))`,
    `• Produção de leite: ${fmt(totalLitros.value)} L em ${milkHistory.value.length} ordenha(s) (média de ${fmt(mediaLitros.value)} L/ordenha)`,
    `• Vacinação: ${vaccineHistory.value.length} aplicação(ões) — ${resumoSanitario.value.emDia} em dia, ${resumoSanitario.value.proximas} próximas, ${resumoSanitario.value.atrasadas} atrasada(s)`,
    `• Atendimentos veterinários: ${vetHistory.value.length} consulta(s)${ultimoVet ? ` (última: ${ultimoVet.consultation_reason || 'Consulta'} em ${formatarData(normalizeDate(ultimoVet))})` : ''}`,
  ].join('\n')
})

async function copiarResumoTexto() {
  try {
    await navigator.clipboard.writeText(textoRelatorio.value)
    toast.sucesso('Resumo do relatório copiado para a área de transferência.')
  } catch {
    toast.erro('Não foi possível copiar automaticamente. Selecione o texto manualmente.')
  }
}

function escaparHtml(valor) {
  return String(valor ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
}

function gerarHtmlRelatorioVisual() {
  const a = animalSelecionado.value
  const linhasVacinas = vacinasRecentes.value.length
    ? vacinasRecentes.value.map((v) => `
      <tr>
        <td>${escaparHtml(formatarData(normalizeDate(v)))}</td>
        <td>${escaparHtml(v.vaccine_name || v.name || '—')}</td>
        <td>${escaparHtml(v.next_vaccination_date ? formatarData(new Date(`${String(v.next_vaccination_date).slice(0, 10)}T00:00:00`)) : '—')}</td>
      </tr>`).join('')
    : '<tr><td colspan="3">Nenhuma vacinação registrada.</td></tr>'

  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>Relatório — ${escaparHtml(tituloEscopo.value)}</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #1a1c19; background: #f5f6f4; margin: 0; padding: 28px; line-height: 1.55; }
    .doc { max-width: 820px; margin: 0 auto; background: #fff; border: 1px solid #dfe3dd; border-radius: 14px; padding: 34px 38px; }
    .head { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #2f6b46; padding-bottom: 16px; margin-bottom: 22px; }
    .brand { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: #2f6b46; }
    h1 { margin: 4px 0 0; font-size: 22px; }
    .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 22px; }
    .kpi { padding: 12px; border: 1px solid #e4e7e2; border-radius: 10px; background: #fafbf9; }
    .kpi small { display: block; font-size: 11px; color: #5f675f; text-transform: uppercase; font-weight: 600; }
    .kpi strong { display: block; margin-top: 4px; font-size: 18px; color: #1a1c19; }
    h2 { font-size: 14px; color: #2f6b46; border-bottom: 1px solid #e4e7e2; padding-bottom: 5px; margin: 22px 0 10px; text-transform: uppercase; letter-spacing: 0.04em; }
    pre { white-space: pre-wrap; font-family: ui-monospace, Consolas, monospace; font-size: 12.5px; background: #f8faf8; border: 1px solid #e4e7e2; border-radius: 8px; padding: 14px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #e4e7e2; }
    th { background: #f2f5f2; font-size: 11px; text-transform: uppercase; color: #4e564f; }
    .foot { margin-top: 26px; padding-top: 12px; border-top: 1px solid #e4e7e2; font-size: 11px; color: #667067; display: flex; justify-content: space-between; }
    @media print { body { background: #fff; padding: 0; } .doc { border: 0; padding: 0; } }
  </style>
</head>
<body>
  <article class="doc">
    <header class="head">
      <div>
        <div class="brand">L.S Management · Gestão de Rebanho</div>
        <h1>Relatório — ${escaparHtml(tituloEscopo.value)}</h1>
        <p style="margin:4px 0 0;color:#667067;font-size:13px;">Emitido em ${escaparHtml(new Date().toLocaleString('pt-BR'))}</p>
      </div>
      ${a ? `<span style="padding:5px 12px;border-radius:999px;background:#eaf2ec;color:#2f6b46;font-size:12px;font-weight:700;">${escaparHtml(rotuloSituacao(a.status))}</span>` : ''}
    </header>
    <section class="kpis">
      <div class="kpi"><small>${ehGrupo.value ? 'Pesagens' : 'Último peso'}</small><strong>${ehGrupo.value ? weightHistory.value.length : `${weightLabel.value} kg`}</strong></div>
      <div class="kpi"><small>Produção leite</small><strong>${fmt(totalLitros.value)} L</strong></div>
      <div class="kpi"><small>Vacinações</small><strong>${vaccineCount.value}</strong></div>
      <div class="kpi"><small>Veterinário</small><strong>${vetHistory.value.length}</strong></div>
    </section>
    <h2>Resumo Estruturado</h2>
    <pre>${escaparHtml(textoRelatorio.value)}</pre>
    <h2>Últimos Registros Sanitários</h2>
    <table>
      <thead><tr><th>Data</th><th>Vacina</th><th>Próxima dose</th></tr></thead>
      <tbody>${linhasVacinas}</tbody>
    </table>
    <footer class="foot">
      <span>L.S Management — Relatório Técnico</span>
      <span>${escaparHtml(tituloEscopo.value)}</span>
    </footer>
  </article>
</body>
</html>`
}

function exportarFormato(formato) {
  const slug = tituloEscopo.value.toLowerCase().replace(/[^a-z0-9]+/g, '-').slice(0, 45)
  if (formato === 'pdf') {
    const html = gerarHtmlRelatorioVisual()
    const win = window.open('', '_blank', 'width=900,height=720')
    if (win) {
      win.document.open()
      win.document.write(html)
      win.document.close()
      win.focus()
      setTimeout(() => { win.print() }, 250)
      toast.sucesso('Relatório aberto para salvar em PDF.')
    } else {
      toast.aviso('Pop-up bloqueado pelo navegador. Libere pop-ups para imprimir em PDF.')
    }
  } else if (formato === 'doc') {
    const html = gerarHtmlRelatorioVisual()
    const doc = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">${html.replace(/^<!DOCTYPE html>\s*<html[^>]*>/i, '')}`
    const url = URL.createObjectURL(new Blob([`\uFEFF${doc}`], { type: 'application/msword;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `relatorio-${slug}.doc`
    link.click()
    URL.revokeObjectURL(url)
    toast.sucesso('Relatório baixado em Word (.doc).')
  } else if (formato === 'txt') {
    const url = URL.createObjectURL(new Blob([`\uFEFF${textoRelatorio.value}`], { type: 'text/plain;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `relatorio-${slug}.txt`
    link.click()
    URL.revokeObjectURL(url)
    toast.sucesso('Resumo textual baixado em .txt.')
  }
  showExportModal.value = false
}

/* ---------- Exportação de Estábulos ---------- */
function textoEstabulosExport() {
  const emitidoEm = new Date().toLocaleString('pt-BR')
  const blocos = estabulosParaExportar.value.map((q) => {
    const animais = animaisDoEstabulo(q.id)
    const ocupacao = q.max_animals ? `${animais.length}/${q.max_animals} cabeças` : `${animais.length} cabeças`
    const area = q.area ? `${fmt(q.area)} m²` : 'Não informada'
    const listaAnimais = animais.length
      ? animais.map((a) => `   - #${a.register_number} ${a.name || 'Sem nome'} | ${nomeRaca(a.breed)} | ${rotuloSituacao(a.status)} | ECC ${Number(a.score || 0).toFixed(1)}`).join('\n')
      : '   - Nenhum animal alocado no momento.'
    return [
      `ESTÁBULO: ${q.name || `Estábulo ${q.id}`}`,
      `Propósito: ${q.description || 'Manejo geral'} | Ocupação: ${ocupacao} | Área: ${area}`,
      `Animais alocados:`,
      listaAnimais,
    ].join('\n')
  })

  return [
    `L.S MANAGEMENT — RELATÓRIO DE ESTÁBULOS`,
    `Emitido em: ${emitidoEm}`,
    `Total de estábulos: ${estabulosParaExportar.value.length} | Animais alocados: ${totalAnimaisEstabulosExport.value} | Capacidade total: ${capacidadeTotalEstabulosExport.value} cabeças`,
    `==================================================`,
    ...blocos,
  ].join('\n\n')
}

function gerarHtmlEstabulos() {
  const emitidoEm = new Date().toLocaleString('pt-BR')
  const secoes = estabulosParaExportar.value.map((q) => {
    const animais = animaisDoEstabulo(q.id)
    const cap = Number(q.max_animals) || 0
    const pct = cap > 0 ? Math.min(100, Math.round((animais.length / cap) * 100)) : 0
    const linhas = animais.length
      ? animais.map((a) => `
        <tr>
          <td>#${escaparHtml(a.register_number)}</td>
          <td><strong>${escaparHtml(a.name || 'Sem nome')}</strong></td>
          <td>${escaparHtml(nomeRaca(a.breed))}</td>
          <td>${escaparHtml(rotuloSituacao(a.status))}</td>
          <td>${Number(a.score || 0).toFixed(1)}</td>
        </tr>`).join('')
      : '<tr><td colspan="5" style="color:#667067;">Nenhum animal alocado neste estábulo.</td></tr>'

    return `
      <section class="stable-block">
        <div class="stable-head">
          <div>
            <h2>${escaparHtml(q.name || `Estábulo ${q.id}`)}</h2>
            <p>${escaparHtml(q.description || 'Manejo geral')} · Área: ${q.area ? `${fmt(q.area)} m²` : 'Não informada'}</p>
          </div>
          <span class="pill">${animais.length} / ${cap || '—'} cabeças${cap ? ` (${pct}%)` : ''}</span>
        </div>
        <table>
          <thead><tr><th>Brinco</th><th>Animal</th><th>Raça</th><th>Situação</th><th>ECC</th></tr></thead>
          <tbody>${linhas}</tbody>
        </table>
      </section>`
  }).join('')

  return `<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>Relatório de Estábulos — L.S Management</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #1a1c19; background: #f5f6f4; margin: 0; padding: 28px; line-height: 1.5; }
    .doc { max-width: 860px; margin: 0 auto; background: #fff; border: 1px solid #dfe3dd; border-radius: 14px; padding: 34px 38px; }
    .head { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #2f6b46; padding-bottom: 16px; margin-bottom: 22px; }
    .brand { font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: #2f6b46; }
    h1 { margin: 4px 0 0; font-size: 22px; }
    .kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 24px; }
    .kpi { padding: 12px 14px; border: 1px solid #e4e7e2; border-radius: 10px; background: #fafbf9; }
    .kpi small { display: block; font-size: 11px; color: #5f675f; text-transform: uppercase; font-weight: 600; }
    .kpi strong { display: block; margin-top: 4px; font-size: 18px; color: #1a1c19; }
    .stable-block { margin-bottom: 22px; border: 1px solid #e4e7e2; border-radius: 10px; overflow: hidden; }
    .stable-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 16px; background: #f4f7f4; border-bottom: 1px solid #e4e7e2; }
    .stable-head h2 { margin: 0; font-size: 15px; color: #1f4d31; }
    .stable-head p { margin: 2px 0 0; font-size: 12px; color: #5f675f; }
    .pill { padding: 4px 10px; border-radius: 999px; background: #e6f2eb; color: #1f4d31; font-size: 12px; font-weight: 700; white-space: nowrap; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 8px 12px; border-bottom: 1px solid #edf0ec; }
    th { background: #fafbf9; font-size: 11px; text-transform: uppercase; color: #4e564f; }
    .foot { margin-top: 24px; padding-top: 12px; border-top: 1px solid #e4e7e2; font-size: 11px; color: #667067; display: flex; justify-content: space-between; }
    @media print { body { background: #fff; padding: 0; } .doc { border: 0; padding: 0; } }
  </style>
</head>
<body>
  <article class="doc">
    <header class="head">
      <div>
        <div class="brand">L.S Management · Estrutura da Fazenda</div>
        <h1>Relatório de Estábulos</h1>
        <p style="margin:4px 0 0;color:#667067;font-size:13px;">Emitido em ${escaparHtml(emitidoEm)}</p>
      </div>
    </header>
    <section class="kpis">
      <div class="kpi"><small>Estábulos no recorte</small><strong>${estabulosParaExportar.value.length}</strong></div>
      <div class="kpi"><small>Animais alocados</small><strong>${totalAnimaisEstabulosExport.value}</strong></div>
      <div class="kpi"><small>Capacidade total</small><strong>${capacidadeTotalEstabulosExport.value} cabeças</strong></div>
    </section>
    ${secoes}
    <footer class="foot">
      <span>L.S Management — Relatório de Estábulos</span>
      <span>${estabulosParaExportar.value.length} estábulo(s)</span>
    </footer>
  </article>
</body>
</html>`
}

function exportarEstabulos(formato) {
  if (!estabulosParaExportar.value.length) return
  const sufixo = selectedStableExportId.value === 'todos'
    ? 'todos'
    : (estabulosParaExportar.value[0]?.name || `estabulo-${selectedStableExportId.value}`).toLowerCase().replace(/[^a-z0-9]+/g, '-').slice(0, 35)

  if (formato === 'pdf') {
    const html = gerarHtmlEstabulos()
    const win = window.open('', '_blank', 'width=940,height=740')
    if (win) {
      win.document.open()
      win.document.write(html)
      win.document.close()
      win.focus()
      setTimeout(() => { win.print() }, 250)
      toast.sucesso('Relatório de estábulos aberto para salvar em PDF.')
    } else {
      toast.aviso('Pop-up bloqueado pelo navegador. Libere pop-ups para imprimir em PDF.')
    }
  } else if (formato === 'doc') {
    const html = gerarHtmlEstabulos()
    const doc = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">${html.replace(/^<!DOCTYPE html>\s*<html[^>]*>/i, '')}`
    const url = URL.createObjectURL(new Blob([`\uFEFF${doc}`], { type: 'application/msword;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `estabulos-${sufixo}.doc`
    link.click()
    URL.revokeObjectURL(url)
    toast.sucesso('Relatório de estábulos baixado em Word (.doc).')
  } else if (formato === 'csv') {
    const cel = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
    const linhas = [['Estábulo', 'Propósito', 'Capacidade', 'Área (m²)', 'Ocupação', 'Brinco', 'Animal', 'Raça', 'Situação', 'ECC']]
    for (const q of estabulosParaExportar.value) {
      const animais = animaisDoEstabulo(q.id)
      const nomeEst = q.name || `Estábulo ${q.id}`
      const prop = q.description || 'Manejo geral'
      const cap = q.max_animals ?? ''
      const area = q.area ?? ''
      if (!animais.length) {
        linhas.push([nomeEst, prop, cap, area, 0, '', 'Sem animais alocados', '', '', ''])
      } else {
        for (const a of animais) {
          linhas.push([
            nomeEst,
            prop,
            cap,
            area,
            animais.length,
            a.register_number ?? '',
            a.name || 'Sem nome',
            nomeRaca(a.breed),
            rotuloSituacao(a.status),
            Number(a.score || 0).toFixed(1),
          ])
        }
      }
    }
    const csv = `\uFEFF${linhas.map((l) => l.map(cel).join(';')).join('\r\n')}`
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `estabulos-${sufixo}.csv`
    link.click()
    URL.revokeObjectURL(url)
    toast.sucesso('Planilha de estábulos exportada em CSV.')
  } else if (formato === 'txt') {
    const url = URL.createObjectURL(new Blob([`\uFEFF${textoEstabulosExport()}`], { type: 'text/plain;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `estabulos-${sufixo}.txt`
    link.click()
    URL.revokeObjectURL(url)
    toast.sucesso('Resumo de estábulos baixado em .txt.')
  }
  showStablesExportModal.value = false
}

/* ---------- Gráfico de evolução de peso (Chart.js) ---------- */
const serieDePeso = computed(() =>
  weightHistory.value
    .map((registro) => ({ data: dataDaPesagem(registro), peso: numericWeight(registro) }))
    .filter((p) => p.data && p.peso > 0)
    .sort((a, b) => a.data - b.data)
)

function gradientArea(context) {
  const { ctx, chartArea } = context.chart
  const accent = chartColor('--accent') || '#2f6b46'
  if (!chartArea) return accent
  const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom)
  gradient.addColorStop(0, `${accent}42`)
  gradient.addColorStop(0.65, `${accent}14`)
  gradient.addColorStop(1, `${accent}00`)
  return gradient
}

const chartData = computed(() => {
  const accent = chartColor('--accent') || '#2f6b46'
  const surface = chartColor('--surface') || '#ffffff'
  return {
    labels: serieDePeso.value.map((p) => formatarData(p.data)),
    datasets: [
      {
        label: 'Peso registrado (kg)',
        data: serieDePeso.value.map((p) => Number(p.peso.toFixed(2))),
        borderColor: accent,
        backgroundColor: gradientArea,
        pointBackgroundColor: accent,
        pointBorderColor: surface,
        pointBorderWidth: 2.5,
        pointRadius: 5,
        pointHoverRadius: 7,
        borderWidth: 3,
        tension: 0.34,
        fill: true,
      },
    ],
  }
})

const chartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  layout: { padding: { left: 2, right: 12 } },
  interaction: { intersect: false, mode: 'index' },
  plugins: {
    legend: {
      display: true,
      position: 'top',
      align: 'end',
      labels: {
        usePointStyle: true,
        pointStyle: 'circle',
        boxWidth: 8,
        boxHeight: 8,
        padding: 14,
        color: chartColor('--text-2') || '#525b53',
        font: { size: 12, weight: '500' },
      },
    },
    tooltip: {
      backgroundColor: 'rgba(15, 20, 17, 0.94)',
      titleColor: '#ffffff',
      bodyColor: '#e9eee9',
      cornerRadius: 10,
      padding: 12,
      callbacks: {
        label: (ctx) => ` Peso: ${Number(ctx.raw).toLocaleString('pt-BR', { maximumFractionDigits: 2 })} kg`,
      },
    },
  },
  scales: {
    x: {
      offset: false,
      border: { display: false },
      grid: { display: false },
      ticks: {
        padding: 8,
        color: chartColor('--text-3'),
        font: { size: 11 },
        maxRotation: 0,
        autoSkip: true,
        maxTicksLimit: 8,
      },
    },
    y: {
      beginAtZero: false,
      grace: '12%',
      border: { display: false, dash: [4, 4] },
      grid: { color: chartColor('--line'), tickLength: 0 },
      ticks: {
        padding: 10,
        color: chartColor('--text-3'),
        font: { size: 11 },
        callback: (value) => `${Number(value).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} kg`,
      },
    },
  },
}))

const descricaoGrafico = computed(() => {
  const serie = serieDePeso.value
  if (serie.length < 2) return 'Sem dados suficientes para o gráfico.'
  const primeiro = serie[0]
  const ultimo = serie[serie.length - 1]
  const delta = (ultimo.peso - primeiro.peso).toFixed(1)
  return `Evolução de peso de ${primeiro.peso} kg para ${ultimo.peso} kg (${delta} kg) em ${serie.length} pesagens.`
})

const listaDaResposta = (data) => {
  if (Array.isArray(data)) return data
  if (Array.isArray(data?.historico)) return data.historico
  if (Array.isArray(data?.results)) return data.results
  return []
}

onMounted(async () => {
  try {
    const [animalsRes, breedsRes, quadrantsRes, movementsRes] = await Promise.all([
      api.get('animals/'),
      api.get('breeds/').catch(() => ({ data: [] })),
      api.getQuadrants().catch(() => ({ data: [] })),
      api.get('animal_movements/').catch(() => ({ data: [] })),
    ])
    animalsList.value = listaDaResposta(animalsRes.data)
    breedsList.value = listaDaResposta(breedsRes.data)
    quadrantsList.value = listaDaResposta(quadrantsRes.data)
    movementsList.value = listaDaResposta(movementsRes.data)
  } catch (error) {
    console.error('Erro ao alimentar dropdown de relatórios:', error)
  }
})

const handleSelectionChange = async () => {
  if (!selectedAnimalId.value) return
  loading.value = true

  try {
    if (selectedAnimalId.value === 'all' || String(selectedAnimalId.value).startsWith('estabulo:')) {
      const [vaccinesRes, milkRes, weightRes, vetRes] = await Promise.all([
        api.getVaccinationsByAnimal(0),
        api.get('milk_production_history/'),
        api.get('weight_history/').catch(() => ({ data: [] })),
        api.getVeterinaryRecords().catch(() => ({ data: [] })),
      ])

      const todasVacinas = listaDaResposta(vaccinesRes.data)
      const todasOrdenhas = listaDaResposta(milkRes.data)
      const todasPesagens = listaDaResposta(weightRes.data)
      const todosVets = listaDaResposta(vetRes.data)

      if (String(selectedAnimalId.value).startsWith('estabulo:')) {
        const idsEscopo = new Set(animaisNoEscopo.value.map((a) => String(a.id)))
        const pertence = (reg) => idsEscopo.has(String(idRelacao(reg.animal ?? reg.animal_id)))
        vaccineHistory.value = todasVacinas.filter(pertence)
        milkHistory.value = todasOrdenhas.filter(pertence)
        weightHistory.value = todasPesagens.filter(pertence)
        vetHistory.value = todosVets.filter(pertence)
      } else {
        vaccineHistory.value = todasVacinas
        milkHistory.value = todasOrdenhas
        weightHistory.value = todasPesagens
        vetHistory.value = todosVets
      }

      weightLabel.value = '0.00'
      vaccineCount.value = String(vaccineHistory.value.length)
      milkCount.value = String(milkHistory.value.length)
      return
    }

    const id = Number(selectedAnimalId.value)
    const target = animalsList.value.find((a) => String(a.id) === String(selectedAnimalId.value))
    const [vaccinesRes, milkRes, weightRes, vetRes] = await Promise.all([
      api.getVaccinationsByAnimal(id),
      api.getMilkProductionByAnimal(id),
      api.getWeightHistoryByAnimal(id),
      api.getVeterinaryRecords(id).catch(() => ({ data: [] })),
    ])

    vaccineHistory.value = listaDaResposta(vaccinesRes.data)
    milkHistory.value = listaDaResposta(milkRes.data)
    weightHistory.value = listaDaResposta(weightRes.data)
    vetHistory.value = listaDaResposta(vetRes.data)

    const latestWeightRecord = [...weightHistory.value].sort((a, b) => {
      const dateA = dataDaPesagem(a)
      const dateB = dataDaPesagem(b)
      return (dateB ? dateB.getTime() : 0) - (dateA ? dateA.getTime() : 0)
    })[0]

    const latestWeight = latestWeightRecord ? numericWeight(latestWeightRecord) : parseFloat(target?.weight || 0)
    weightLabel.value = latestWeight ? latestWeight.toFixed(1) : '0.0'
    vaccineCount.value = String(vaccineHistory.value.length)
    milkCount.value = String(milkHistory.value.length)
  } catch (error) {
    console.error('Erro ao carregar histórico real de relatórios:', error)
    toast.erro('Não foi possível carregar todos os dados do relatório.')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.relatorio-selector-card { margin-bottom: 20px; }

.relatorio-selector {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
}

.relatorio-selector__field {
  flex: 1;
  min-width: 280px;
  max-width: 480px;
  margin: 0;
}

.relatorio-selector__badges {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.relatorio-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.relatorio-kpi {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--surface);
  box-shadow: var(--shadow-card);
}

.relatorio-kpi > div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.relatorio-kpi__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  flex: none;
  border-radius: 12px;
}

.relatorio-kpi__icon--accent { background: var(--accent-soft); color: var(--accent); }
.relatorio-kpi__icon--info { background: var(--info-soft); color: var(--info); }
.relatorio-kpi__icon--warn { background: var(--warn-soft); color: var(--warn); }
.relatorio-kpi__icon--danger { background: var(--danger-soft); color: var(--danger); }

.relatorio-kpi > div small {
  display: block;
  color: var(--text-2);
  font-size: var(--fs-xs);
  font-weight: 500;
  line-height: 1.25;
}

.relatorio-kpi > div strong {
  display: block;
  font-family: var(--font-mono);
  font-size: var(--fs-xl);
  font-weight: 600;
  line-height: 1.15;
  color: var(--text);
}

.relatorio-kpi > div span {
  display: block;
  color: var(--text-3);
  font-size: var(--fs-xs);
  line-height: 1.3;
}

.relatorio-pie-wrap {
  position: relative;
  height: 270px;
  padding: 10px 0;
}

.relatorio-chart-wrap {
  position: relative;
  height: 290px;
  padding: 6px 0;
}

.relatorio-texto {
  margin: 0;
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  line-height: 1.65;
  white-space: pre-wrap;
  overflow-x: auto;
}

.relatorio-export-grid {
  display: grid;
  gap: 10px;
}

.relatorio-export-option {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px 14px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text);
  text-align: left;
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), background var(--dur) var(--ease), transform var(--dur-fast) var(--ease);
}

.relatorio-export-option:hover {
  border-color: var(--accent-line);
  background: var(--surface);
  transform: translateY(-1px);
}

.relatorio-export-option > div {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 2px;
}

.relatorio-export-option strong { font-size: var(--fs-md); font-weight: 600; }
.relatorio-export-option small { font-size: var(--fs-xs); color: var(--text-3); }

.relatorio-export-badge {
  display: grid;
  place-items: center;
  width: 44px;
  height: 36px;
  flex: none;
  border-radius: var(--r);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  font-weight: 700;
}

.relatorio-export-badge--pdf { background: var(--danger-soft); color: var(--danger); }
.relatorio-export-badge--doc { background: var(--info-soft); color: var(--info); }
.relatorio-export-badge--csv { background: var(--warn-soft); color: var(--warn); }
.relatorio-export-badge--txt { background: var(--accent-soft); color: var(--accent); }

.relatorio-stable-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  padding: 10px 14px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--surface-2);
  color: var(--text-2);
  font-size: var(--fs-xs);
}

.relatorio-stable-summary strong {
  color: var(--text);
  font-family: var(--font-mono);
}

@media (max-width: 960px) {
  .relatorio-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 560px) {
  .relatorio-kpis { grid-template-columns: 1fr; }
}
</style>
