<template>
  <AppShell>
    <div class="page page--wide insemination-page">
      <PageHeader
        titulo="Inseminações"
        descricao="Registre o acasalamento e acompanhe ultrassons e o histórico reprodutivo do rebanho."
        voltar-rotulo="Painel"
        :voltar-para="painel"
      />

      <section class="insem-kpis" aria-label="Indicadores de inseminação">
        <button type="button" class="insem-kpi" @click="aba = 'registro'">
          <span class="insem-kpi__icon insem-kpi__icon--info"><AppIcon name="dna" :size="18" /></span>
          <span>
            <small>Total de inseminações</small>
            <strong>{{ inseminations.length }}</strong>
          </span>
        </button>
        <button type="button" class="insem-kpi" :class="{ 'is-warn': resumo.ultrassom > 0 }" @click="aba = 'ultrassons'">
          <span class="insem-kpi__icon insem-kpi__icon--warn"><AppIcon name="stethoscope" :size="18" /></span>
          <span>
            <small>Ultrassons pendentes</small>
            <strong>{{ resumo.ultrassom }}</strong>
          </span>
        </button>
        <button type="button" class="insem-kpi" @click="aba = 'ultrassons'">
          <span class="insem-kpi__icon insem-kpi__icon--accent"><AppIcon name="clock" :size="18" /></span>
          <span>
            <small>Aguardando prazo</small>
            <strong>{{ resumo.aguardando }}</strong>
          </span>
        </button>
        <button type="button" class="insem-kpi" :class="{ 'is-warn': resumo.diagnosticoAtrasado > 0 }" @click="aba = 'diagnostico'">
          <span class="insem-kpi__icon insem-kpi__icon--danger"><AppIcon name="clipboard" :size="18" /></span>
          <span>
            <small>Diagnósticos em atraso</small>
            <strong>{{ resumo.diagnosticoAtrasado }}</strong>
          </span>
        </button>
      </section>

      <p v-if="error" class="alert alert--danger" role="alert">
        <AppIcon name="alert" :size="16" />
        <span>{{ error }}</span>
      </p>
      <p v-if="notice" class="alert alert--ok" role="status">
        <AppIcon name="check-circle" :size="16" />
        <span>{{ notice }}</span>
      </p>

      <AppTabs v-model="aba" id-base="insem" label="Reprodução" :tabs="abas" />

      <div
        v-if="aba === 'registro'"
        id="insem-panel-registro"
        class="insemination__panel"
        role="tabpanel"
        aria-labelledby="insem-tab-registro"
      >
      <section class="card">
        <header class="card__head">
          <div class="insemination__heading">
            <span class="icon-tile icon-tile--info"><AppIcon name="dna" :size="18" /></span>
            <div>
              <h2 class="card__title">Registrar inseminação</h2>
              <p class="card__desc">Informe a matriz, o touro e a data do procedimento.</p>
            </div>
          </div>
          <span class="badge">{{ inseminations.length }} registros</span>
        </header>

        <form class="card__body stack" @submit.prevent="saveInsemination">
          <div v-if="!loading && (!animals.length || !bulls.length)" class="alert alert--warn" role="status">
            <AppIcon name="info" :size="16" />
            <span>
              {{ !animals.length ? 'Cadastre animais antes de lançar uma inseminação.' : 'Cadastre touros antes de lançar uma inseminação.' }}
            </span>
          </div>

          <div class="field">
            <label class="field__label" for="procedure-type">Tipo de procedimento</label>
            <select id="procedure-type" v-model="procedureType" class="select" :disabled="loading || saving">
              <option value="insemination">Inseminação artificial (IA)</option>
              <option value="embryo-transfer">Transplante de embrião (TE)</option>
            </select>
          </div>

          <div class="grid grid--3">
            <div class="field">
              <label class="field__label" for="insemination-mother">Matriz {{ procedureType === 'embryo-transfer' ? '(receptora)' : '' }}</label>
              <select id="insemination-mother" v-model.number="form.mother" class="select" required :disabled="loading || saving || !animals.length">
                <option value="" disabled>Selecione a matriz...</option>
                <option v-for="animal in animals" :key="animal.id" :value="animal.id">
                  {{ animal.name || 'Sem nome' }} · #{{ animal.register_number }}
                </option>
              </select>
            </div>
            <div v-if="procedureType === 'embryo-transfer'" class="field">
              <label class="field__label" for="insemination-donor">Doadora do embrião</label>
              <select id="insemination-donor" v-model="donorId" class="select" :disabled="loading || saving || !animals.length">
                <option value="">Opcional — selecione a doadora...</option>
                <option v-for="animal in animals" :key="animal.id" :value="String(animal.id)">
                  {{ animal.name || 'Sem nome' }} · #{{ animal.register_number }}
                </option>
              </select>
            </div>
            <div class="field">
              <label class="field__label" for="insemination-father">
                {{ procedureType === 'embryo-transfer' ? 'Pai genético do embrião' : 'Touro' }}
              </label>
              <select id="insemination-father" v-model.number="form.father" class="select" required :disabled="loading || saving || !bulls.length">
                <option value="" disabled>Selecione o touro...</option>
                <option v-for="bull in bulls" :key="bull.id" :value="bull.id">
                  {{ bull.name }} · #{{ bull.register_number }}
                </option>
              </select>
            </div>
            <div class="field">
              <label class="field__label" for="insemination-date">{{ procedureType === 'embryo-transfer' ? 'Data do transplante' : 'Data da inseminação' }}</label>
              <input id="insemination-date" v-model="form.date" class="input" type="date" required :disabled="saving">
            </div>
            <div v-if="procedureType === 'embryo-transfer'" class="field span-full">
              <label class="field__label" for="embryo-reference">Identificação do embrião / observação</label>
              <input id="embryo-reference" v-model="embryoReference" class="input" type="text" maxlength="100" placeholder="Opcional">
            </div>
          </div>

          <footer class="insem-form__foot">
            <span class="insem-form__hint">
              <AppIcon name="info" :size="15" />
              <span>{{ loading ? 'Carregando dados reprodutivos...' : `${animals.length} matrizes · ${bulls.length} touros · Idade mínima (13 meses) e parentesco validados pelo servidor.` }}</span>
            </span>
            <button type="submit" class="btn btn--primary" :disabled="loading || saving || !animals.length || !bulls.length">
              <AppIcon name="plus" :size="15" />
              {{ saving ? 'Salvando...' : procedureType === 'embryo-transfer' ? 'Registrar transplante' : 'Registrar inseminação' }}
            </button>
          </footer>
        </form>
      </section>

      </div>

      <div
        v-else-if="aba === 'diagnostico'"
        id="insem-panel-diagnostico"
        class="insemination__panel"
        role="tabpanel"
        aria-labelledby="insem-tab-diagnostico"
      >
      <section class="card insemination__diagnosis">
        <header class="card__head">
          <div>
            <h2 class="card__title">Diagnóstico de prenhez</h2>
            <p class="card__desc">Confirme clinicamente se a matriz está prenha ou vazia.</p>
          </div>
          <span class="badge">{{ gestacoesConfirmadas.length }} prenha(s)</span>
        </header>
        <form class="card__body stack" @submit.prevent="saveDiagnosis">
          <div class="field">
            <label class="field__label" for="diagnosis-insemination">Procedimento reprodutivo</label>
            <select id="diagnosis-insemination" ref="diagnosisSelect" v-model="diagnosis.insemination" class="select" required :disabled="loading || savingDiagnosis || !inseminations.length">
              <option value="" disabled>Selecione uma inseminação ou TE...</option>
              <option v-for="item in orderedInseminations" :key="item.id" :value="item.id">
                {{ animalName(item.mother) }} · {{ formatDate(item.date) }} · {{ item.method === 'TE' ? 'TE' : 'IA' }} ({{ rotuloDiagnostico(item.pregnancy_status) }})
              </option>
            </select>
          </div>
          <div class="grid grid--2">
            <div class="field">
              <label class="field__label" for="diagnosis-result">Resultado clínico</label>
              <select id="diagnosis-result" v-model="diagnosis.result" class="select" required :disabled="savingDiagnosis">
                <option value="" disabled>Selecione...</option>
                <option value="pregnant">Prenhez confirmada (Prenha)</option>
                <option value="empty">Vazia</option>
                <option value="pending">Aguardando diagnóstico</option>
              </select>
            </div>
            <div class="field">
              <label class="field__label" for="diagnosis-date">Data do diagnóstico</label>
              <input id="diagnosis-date" v-model="diagnosis.date" class="input" type="date" required :disabled="savingDiagnosis">
            </div>
          </div>
          <div class="row">
            <button type="submit" class="btn btn--primary" :disabled="savingDiagnosis || !diagnosis.insemination || !diagnosis.result">
              <AppIcon name="check-circle" :size="15" />
              {{ savingDiagnosis ? 'Salvando...' : 'Salvar diagnóstico' }}
            </button>
            <RouterLink
              v-if="diagnosticoSelecionado?.pregnancy_status === 'pregnant'"
              to="/nascimento-genealogia"
              class="btn"
            >
              <AppIcon name="animal" :size="15" />
              Iniciar nascimento pela prenhez
            </RouterLink>
          </div>
        </form>
      </section>
      </div>

      <div
        v-else-if="aba === 'ultrassons'"
        id="insem-panel-ultrassons"
        class="insemination__panel"
        role="tabpanel"
        aria-labelledby="insem-tab-ultrassons"
      >
      <section v-if="!loading && inseminations.length" class="grid grid--auto insemination__summary" aria-label="Acompanhamento de ultrassons">
        <article class="stat">
          <span class="stat__label"><AppIcon name="stethoscope" :size="15" />Ultrassons pendentes</span>
          <strong class="stat__value" :class="{ 'insemination__value--warn': resumo.ultrassom }">{{ resumo.ultrassom }}</strong>
          <span class="stat__foot">Inseminadas entre 30 e 90 dias atrás</span>
        </article>
        <article class="stat">
          <span class="stat__label"><AppIcon name="clock" :size="15" />Aguardando prazo</span>
          <strong class="stat__value">{{ resumo.aguardando }}</strong>
          <span class="stat__foot">Inseminadas há menos de 30 dias</span>
        </article>
        <article class="stat">
          <span class="stat__label"><AppIcon name="clipboard" :size="15" />Diagnósticos em atraso</span>
          <strong class="stat__value">{{ resumo.diagnosticoAtrasado }}</strong>
          <span class="stat__foot">Inseminadas há mais de 90 dias, sem confirmação</span>
        </article>
      </section>


      <section class="card insemination__history">
        <header class="card__head">
          <div>
            <h2 class="card__title">Consultar inseminações por matriz</h2>
            <p class="card__desc">Escolha uma matriz para mostrar somente os registros relacionados a ela.</p>
          </div>
        </header>
        <div class="card__body stack">
          <div class="field">
            <label class="field__label" for="ultrasound-mother">Matriz</label>
            <select id="ultrasound-mother" v-model="filtroMatriz" class="select" :disabled="loading || !animals.length">
              <option value="">Selecione uma matriz para consultar...</option>
              <option v-for="animal in animals" :key="animal.id" :value="String(animal.id)">
                {{ animal.name || 'Sem nome' }} · #{{ animal.register_number }}
              </option>
            </select>
          </div>
          <div v-if="loading" class="loading"><span class="spinner" aria-hidden="true"></span>Carregando inseminações...</div>
          <div v-else-if="!filtroMatriz" class="empty">
            <AppIcon name="search" :size="28" />
            <p class="empty__desc">Selecione uma matriz para consultar os registros.</p>
          </div>
          <div v-else-if="!inseminacoesDaMatriz.length" class="empty">
            <AppIcon name="dna" :size="28" />
            <p class="empty__desc">Nenhuma inseminação encontrada para esta matriz.</p>
          </div>
          <div v-else class="table-wrap">
          <table class="table">
            <thead>
              <tr><th>Data</th><th>Método</th><th>Matriz</th><th>Touro</th><th>Acompanhamento</th><th>Diagnóstico</th><th>Ações</th></tr>
            </thead>
            <tbody>
              <tr v-for="item in inseminacoesDaMatriz" :key="item.id">
                <td class="mono nowrap">{{ formatDate(item.date) }}</td>
                <td><span class="badge">{{ item.method === 'TE' ? 'TE' : 'IA' }}</span></td>
                <td>
                  <RouterLink :to="{ name: 'animal-detail', params: { id: idRelacao(item.mother) } }" class="insemination__animal">
                    {{ animalName(item.mother) }}
                  </RouterLink>
                </td>
                <td>{{ bullName(item.father) }}</td>
                <td>
                  <span v-if="situacao(item)" class="badge" :class="situacao(item).classe">
                    <span class="badge__dot"></span>{{ situacao(item).rotulo }}
                  </span>
                  <span v-else class="text-muted">—</span>
                </td>
                <td>
                  <span class="badge" :class="badgeDiagnostico(item.pregnancy_status)">
                    <span class="badge__dot"></span>
                    {{ rotuloDiagnostico(item.pregnancy_status) }}
                  </span>
                </td>
                <td>
                  <button type="button" class="btn btn--sm" @click="prepararDiagnostico(item)">
                    Diagnóstico
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
          </div>
        </div>
      </section>

      </div>

      <div
        v-else
        id="insem-panel-secagem"
        class="insemination__panel"
        role="tabpanel"
        aria-labelledby="insem-tab-secagem"
      >
      <section class="card insemination__drying">
          <header class="card__head">
            <div>
              <h2 class="card__title">Controle de secagem</h2>
              <p class="card__desc">Registre a data de secagem vinculada a uma prenhez confirmada.</p>
            </div>
            <span class="badge badge--ok">{{ gestacoesConfirmadas.length }} gestação(ões) ativa(s)</span>
          </header>
          <div v-if="!gestacoesConfirmadas.length" class="empty">
            <AppIcon name="calendar" :size="28" />
            <p class="empty__title">Nenhuma prenhez confirmada</p>
            <p class="empty__desc">Confirme um diagnóstico positivo na aba Diagnóstico para controlar a secagem.</p>
          </div>
          <form v-else class="card__body stack" @submit.prevent="saveDrying">
            <div class="field">
              <label class="field__label" for="drying-insemination">Gestação confirmada</label>
              <select id="drying-insemination" v-model="drying.insemination" class="select" required :disabled="savingDrying">
                <option value="" disabled>Selecione uma matriz prenha...</option>
                <option v-for="item in gestacoesConfirmadas" :key="item.id" :value="item.id">
                  {{ animalName(item.mother) }} · Parto previsto: {{ formatDate(item.expected_calving_date) }}
                  {{ item.dry_off_completed ? ' [Secagem concluída]' : '' }}
                </option>
              </select>
            </div>
            <div class="grid grid--2">
              <div class="field">
                <label class="field__label" for="drying-date">Data da secagem</label>
                <input id="drying-date" v-model="drying.date" class="input" type="date" required :disabled="savingDrying">
              </div>
              <div class="field">
                <label class="field__label" for="drying-notes">Observação</label>
                <input id="drying-notes" v-model="drying.notes" class="input" type="text" placeholder="Opcional" :disabled="savingDrying">
              </div>
            </div>
            <div>
              <button type="submit" class="btn btn--primary" :disabled="savingDrying || !drying.insemination || !drying.date">
                <AppIcon name="check-circle" :size="15" />
                {{ savingDrying ? 'Salvando...' : 'Registrar secagem' }}
              </button>
            </div>

            <div class="table-wrap">
              <table class="table table--responsive">
                <thead>
                  <tr>
                    <th>Matriz</th>
                    <th>Inseminação</th>
                    <th>Secagem prevista</th>
                    <th>Parto previsto</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in gestacoesConfirmadas" :key="`dry-${item.id}`">
                    <td data-label="Matriz" class="cell-strong">{{ animalName(item.mother) }}</td>
                    <td data-label="Inseminação" class="mono">{{ formatDate(item.date) }}</td>
                    <td data-label="Secagem" class="mono">{{ formatDate(item.drying_date || item.suggested_drying_date) }}</td>
                    <td data-label="Parto previsto" class="mono">{{ formatDate(item.expected_calving_date) }}</td>
                    <td data-label="Status">
                      <span class="badge" :class="item.dry_off_completed ? 'badge--ok' : 'badge--warn'">
                        <span class="badge__dot"></span>
                        {{ item.dry_off_completed ? 'Secagem realizada' : 'Aguardando secagem' }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </form>
      </section>
      </div>
    </div>
  </AppShell>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import api from '@/services/api';
import { toast } from '@/services/toast';
import AppShell from '@/components/layout/AppShell.vue';
import AppIcon from '@/components/ui/AppIcon.vue';
import AppTabs from '@/components/ui/AppTabs.vue';
import PageHeader from '@/components/layout/PageHeader.vue';
import { painelDoPapel } from '@/services/auth';
import { idRelacao } from '@/utils/animalMovementUtils';
import { apiErrorMessage } from '@/utils/apiError';
import {
  situacaoDaInseminacao,
  ultimaInseminacaoPorMatriz,
} from '@/utils/reproducaoUtils';

const route = useRoute();
const painel = computed(() => painelDoPapel());
const animals = ref([]);
const bulls = ref([]);
const inseminations = ref([]);
const abasValidas = ['registro', 'diagnostico', 'ultrassons', 'secagem'];
const abaInicial = abasValidas.includes(route.query.aba) ? route.query.aba : 'registro';
const aba = ref(abaInicial);

watch(() => route.query.aba, (novaAba) => {
  if (abasValidas.includes(novaAba)) aba.value = novaAba;
});
const loading = ref(true);
const saving = ref(false);
const savingDiagnosis = ref(false);
const savingDrying = ref(false);
const error = ref('');
const notice = ref('');
const form = ref({ mother: '', father: '', date: todayIso() });
const procedureType = ref('insemination');
const donorId = ref('');
const embryoReference = ref('');
const diagnosis = ref({ insemination: '', result: '', date: todayIso() });
const diagnosisSelect = ref(null);
const filtroMatriz = ref('');
const drying = ref({ insemination: '', date: todayIso(), notes: '' });

const orderedInseminations = computed(() =>
  [...inseminations.value].sort((a, b) => String(b.date).localeCompare(String(a.date)))
);
const gestacoesConfirmadas = computed(() =>
  orderedInseminations.value.filter((item) => item.pregnancy_status === 'pregnant')
);
const diagnosticoSelecionado = computed(() =>
  inseminations.value.find((item) => String(item.id) === String(diagnosis.value.insemination)) || null
);

function rotuloDiagnostico(status) {
  if (status === 'pregnant') return 'Prenha';
  if (status === 'empty') return 'Vazia';
  return 'Aguardando diagnóstico';
}

function badgeDiagnostico(status) {
  if (status === 'pregnant') return 'badge--ok';
  if (status === 'empty') return 'badge--danger';
  return 'badge--warn';
}
const inseminacoesDaMatriz = computed(() =>
  orderedInseminations.value.filter((item) => String(idRelacao(item.mother)) === filtroMatriz.value)
);

const ultimaPorMatriz = computed(() => ultimaInseminacaoPorMatriz(inseminations.value, idRelacao));

const ROTULOS_SITUACAO = {
  aguardando: { rotulo: 'Aguardando prazo do ultrassom', classe: '' },
  ultrassom: { rotulo: 'Ultrassom pendente', classe: 'badge--warn' },
  'diagnostico-atrasado': { rotulo: 'Diagnóstico pendente', classe: 'badge--warn' },
};

function situacao(item) {
  if (item.pregnancy_status && item.pregnancy_status !== 'pending') return null;
  const matriz = String(idRelacao(item.mother));
  if (ultimaPorMatriz.value.get(matriz)?.id !== item.id) return null;
  const info = situacaoDaInseminacao(item.date);
  if (!info) return null;
  const base = ROTULOS_SITUACAO[info.fase];
  return { info, rotulo: base.rotulo, classe: base.classe };
}

const resumo = computed(() => {
  const totais = { ultrassom: 0, aguardando: 0, diagnosticoAtrasado: 0 };
  for (const item of ultimaPorMatriz.value.values()) {
    if (item.pregnancy_status && item.pregnancy_status !== 'pending') continue;
    const info = situacaoDaInseminacao(item.date);
    if (!info) continue;
    if (info.fase === 'ultrassom') totais.ultrassom += 1;
    if (info.fase === 'aguardando') totais.aguardando += 1;
    if (info.fase === 'diagnostico-atrasado') totais.diagnosticoAtrasado += 1;
  }
  return totais;
});

const abas = computed(() => [
  { id: 'registro', label: 'Registrar', icon: 'dna' },
  { id: 'diagnostico', label: 'Diagnóstico', icon: 'stethoscope' },
  { id: 'ultrassons', label: 'Ultrassons', icon: 'stethoscope', count: resumo.value.ultrassom, warn: true },
  { id: 'secagem', label: 'Secagem', icon: 'calendar' },
]);

async function prepararDiagnostico(item) {
  diagnosis.value.insemination = item.id;
  aba.value = 'diagnostico';
  await nextTick();
  diagnosisSelect.value?.focus();
}

function todayIso() {
  const date = new Date();
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function listFromResponse(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  throw new Error('A API retornou um formato de lista inesperado.');
}

function formatDate(value) {
  if (!value) return '—';
  return new Date(`${value}T00:00:00`).toLocaleDateString('pt-BR');
}

function animalName(animalRef) {
  const id = idRelacao(animalRef);
  const animal = animals.value.find((item) => String(item.id) === String(id));
  return animal ? `${animal.name || 'Sem nome'} · #${animal.register_number}` : 'Animal';
}

function bullName(bullRef) {
  const id = idRelacao(bullRef);
  const bull = bulls.value.find((item) => String(item.id) === String(id));
  return bull ? `${bull.name} · #${bull.register_number}` : 'Touro';
}

async function loadData() {
  loading.value = true;
  error.value = '';
  try {
    const [animalsResponse, bullsResponse, inseminationsResponse] = await Promise.all([
      api.getAnimals(),
      api.get('bulls/'),
      api.get('inseminations/'),
    ]);
    animals.value = listFromResponse(animalsResponse.data);
    bulls.value = listFromResponse(bullsResponse.data);
    inseminations.value = listFromResponse(inseminationsResponse.data);
  } catch (loadError) {
    console.error('Erro ao carregar dados de inseminação:', loadError);
    error.value = apiErrorMessage(loadError, 'Não foi possível carregar os dados de reprodução.');
  } finally {
    loading.value = false;
  }
}

async function saveInsemination() {
  if (saving.value) return;
  saving.value = true;
  error.value = '';
  notice.value = '';
  try {
    const isTE = procedureType.value === 'embryo-transfer';
    const notesParts = [];
    if (isTE && donorId.value) notesParts.push(`Doadora: ${animalName(donorId.value)}`);
    if (isTE && embryoReference.value.trim()) notesParts.push(`Embrião: ${embryoReference.value.trim()}`);

    const response = await api.post('inseminations/', {
      mother: form.value.mother,
      father: form.value.father,
      date: form.value.date,
      method: isTE ? 'TE' : 'IA',
      notes: notesParts.join(' · '),
    });
    inseminations.value = [response.data, ...inseminations.value];
    const msg = isTE ? 'Transplante de embrião registrado com sucesso.' : 'Inseminação registrada com sucesso.';
    notice.value = msg;
    toast.sucesso(msg);
    form.value = { mother: '', father: '', date: todayIso() };
    donorId.value = '';
    embryoReference.value = '';
  } catch (saveError) {
    console.error('Erro ao registrar procedimento reprodutivo:', saveError);
    error.value = apiErrorMessage(saveError, 'Não foi possível registrar o procedimento.');
    toast.erro(error.value);
  } finally {
    saving.value = false;
  }
}

async function saveDiagnosis() {
  if (savingDiagnosis.value || !diagnosis.value.insemination || !diagnosis.value.result) return;
  savingDiagnosis.value = true;
  error.value = '';
  notice.value = '';
  try {
    const response = await api.patch(`inseminations/${diagnosis.value.insemination}/`, {
      pregnancy_status: diagnosis.value.result,
      diagnosis_date: diagnosis.value.date || todayIso(),
    });
    inseminations.value = inseminations.value.map((item) =>
      String(item.id) === String(response.data.id) ? response.data : item
    );
    const msg = `Diagnóstico atualizado: ${rotuloDiagnostico(response.data.pregnancy_status)}.`;
    notice.value = msg;
    toast.sucesso(msg);
  } catch (err) {
    console.error('Erro ao salvar diagnóstico:', err);
    error.value = apiErrorMessage(err, 'Não foi possível salvar o diagnóstico.');
    toast.erro(error.value);
  } finally {
    savingDiagnosis.value = false;
  }
}

async function saveDrying() {
  if (savingDrying.value || !drying.value.insemination || !drying.value.date) return;
  savingDrying.value = true;
  error.value = '';
  notice.value = '';
  try {
    const response = await api.patch(`inseminations/${drying.value.insemination}/`, {
      drying_date: drying.value.date,
      dry_off_completed: true,
      notes: drying.value.notes || undefined,
    });
    inseminations.value = inseminations.value.map((item) =>
      String(item.id) === String(response.data.id) ? response.data : item
    );
    const msg = 'Secagem registrada com sucesso para a gestação selecionada.';
    notice.value = msg;
    toast.sucesso(msg);
    drying.value = { insemination: '', date: todayIso(), notes: '' };
  } catch (err) {
    console.error('Erro ao registrar secagem:', err);
    error.value = apiErrorMessage(err, 'Não foi possível registrar a secagem.');
    toast.erro(error.value);
  } finally {
    savingDrying.value = false;
  }
}

onMounted(loadData);
</script>

<style scoped>
.insem-kpis {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}

.insem-kpi {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--surface);
  color: var(--text);
  font: inherit;
  text-align: left;
  cursor: pointer;
  box-shadow: var(--shadow-card);
  transition: transform var(--dur) var(--ease), border-color var(--dur) var(--ease), box-shadow var(--dur) var(--ease);
}

.insem-kpi:hover {
  transform: translateY(-2px);
  border-color: var(--accent-line);
  box-shadow: var(--shadow-hover);
}

.insem-kpi.is-warn {
  border-color: var(--warn-line);
  background: var(--warn-soft);
}

.insem-kpi__icon {
  display: grid;
  width: 40px;
  height: 40px;
  flex: none;
  place-items: center;
  border-radius: 11px;
}

.insem-kpi__icon--info { background: var(--info-soft); color: var(--info); }
.insem-kpi__icon--warn { background: var(--warn-soft); color: var(--warn); }
.insem-kpi__icon--accent { background: var(--accent-soft); color: var(--accent); }
.insem-kpi__icon--danger { background: var(--danger-soft); color: var(--danger); }

.insem-kpi small {
  display: block;
  color: var(--text-3);
  font-size: var(--fs-xs);
}

.insem-kpi strong {
  display: block;
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: var(--fs-xl);
  font-weight: 600;
}

.insem-form__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
  padding-top: 14px;
  border-top: 1px solid var(--line);
}

.insem-form__hint {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: var(--text-3);
  font-size: var(--fs-xs);
}

@media (max-width: 900px) {
  .insem-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 520px) {
  .insem-kpis { grid-template-columns: 1fr; }
}
.insemination__heading { display: flex; align-items: center; gap: 12px; }
.insemination__history { margin-top: 20px; }
.insemination__summary { margin-top: 20px; }
.insemination__value--warn { color: var(--warn); }
.insemination__hint { display: block; color: var(--text-3); font-size: var(--fs-xs); font-family: var(--font-sans); }
.insemination__animal { color: var(--text); font-weight: 600; }
.insemination__animal:hover { color: var(--accent); }
.insemination__panel > :first-child { margin-top: 0; }
.insemination__summary .stat__label > svg { color: var(--accent); }
.insemination__summary .stat:nth-child(1) .stat__label > svg { color: var(--warn); }
.insemination__summary .stat:nth-child(3) .stat__label > svg { color: var(--info); }
</style>
