<template>
  <AppShell>
    <div class="page">
      <PageHeader
        :titulo="tituloPagina"
        :descricao="descricaoPagina"
        voltar-rotulo="Painel"
        :voltar-para="painel"
      />

      <p v-if="error" class="alert alert--danger" role="alert">
        <AppIcon name="alert" :size="16" />
        <span>{{ error }}</span>
      </p>
      <p v-if="notice" class="alert alert--warn" role="status">
        <AppIcon name="alert" :size="16" />
        <span>{{ notice }}</span>
      </p>

      <section class="bg-kpis" aria-label="Resumo de nascimentos e genealogia">
        <article class="bg-kpi">
          <span class="bg-kpi__icon bg-kpi__icon--accent"><AppIcon name="animal" :size="18" /></span>
          <div>
            <small>Nascimentos vinculados</small>
            <strong>{{ linkedBirths.length }}</strong>
          </div>
        </article>
        <article class="bg-kpi">
          <span class="bg-kpi__icon bg-kpi__icon--warn"><AppIcon name="clipboard" :size="18" /></span>
          <div>
            <small>Sem nascimento vinculado</small>
            <strong>{{ animalsWithoutBirth.length }}</strong>
          </div>
        </article>
        <article class="bg-kpi">
          <span class="bg-kpi__icon bg-kpi__icon--info"><AppIcon name="dna" :size="18" /></span>
          <div>
            <small>Inseminações registradas</small>
            <strong>{{ inseminations.length }}</strong>
          </div>
        </article>
      </section>

      <AppTabs
        v-model="activeTab"
        :tabs="genealogyTabs"
        label="Nascimento e genealogia"
        id-base="birth-gen"
      />

      <div
        v-if="activeTab === 'birth'"
        id="birth-gen-panel-birth"
        class="birth-genealogy__panel"
        role="tabpanel"
        aria-labelledby="birth-gen-tab-birth"
        tabindex="0"
      >
        <section class="card">
          <header class="card__head">
            <div class="list__main">
              <span class="icon-tile icon-tile--accent"><AppIcon name="animal" :size="17" /></span>
              <div>
                <h2 class="card__title">Registrar nascimento</h2>
                <p class="card__desc">Informe data, peso e ocorrência. O registro será vinculado ao bovino escolhido.</p>
              </div>
            </div>
          </header>

          <form class="card__body stack" @submit.prevent="saveBirth">
            <div class="grid grid--2">
              <div class="field">
                <label class="field__label" for="calf">Bovino</label>
                <select id="calf" v-model.number="form.animalId" class="select" required :disabled="loading || saving || Boolean(pendingLink)">
                  <option value="" disabled>Selecione um bovino sem nascimento vinculado...</option>
                  <option v-for="animal in animalsWithoutBirth" :key="animal.id" :value="animal.id">
                    {{ animal.name }} · #{{ animal.register_number }}
                  </option>
                </select>
              </div>
              <div class="field">
                <label class="field__label" for="birth-occurrence">Ocorrência</label>
                <select id="birth-occurrence" v-model.number="form.occurrence" class="select" required :disabled="loading || saving">
                  <option value="" disabled>Selecione...</option>
                  <option v-for="occurrence in occurrences" :key="occurrence.id" :value="occurrence.id">{{ occurrence.description }}</option>
                </select>
              </div>
              <div class="field">
                <label class="field__label" for="birth-date">Data do nascimento</label>
                <input id="birth-date" v-model="form.date" class="input" type="date" required :disabled="saving">
              </div>
              <div class="field">
                <label class="field__label" for="birth-weight">Peso ao nascer (kg)</label>
                <input id="birth-weight" v-model.number="form.weight" class="input" type="number" min="0" step="0.01" required :disabled="saving">
              </div>
              <div class="field">
                <label class="field__label" for="birth-ecc">ECC no parto (1,0 a 5,0)</label>
                <input
                  id="birth-ecc"
                  v-model="form.ecc"
                  class="input"
                  type="number"
                  min="1"
                  max="5"
                  step="0.1"
                  placeholder="Opcional — ex: 3.5"
                  :disabled="saving"
                >
              </div>
              <div class="field">
                <label class="field__label" for="birth-insemination">Inseminação relacionada (opcional)</label>
                <select id="birth-insemination" v-model.number="form.insemination" class="select" :disabled="loading || saving || directParents">
                  <option value="">Não informada</option>
                  <option v-for="item in inseminations" :key="item.id" :value="item.id">
                    {{ inseminationLabel(item) }}
                  </option>
                </select>
              </div>
              <div class="field span-full">
                <label class="birth-genealogy__direct-toggle">
                  <input v-model="directParents" type="checkbox" :disabled="saving || Boolean(form.insemination)" @change="toggleDirectParents">
                  <span>Informar pai e mãe diretamente, sem inseminação</span>
                </label>
              </div>
              <template v-if="directParents">
                <div class="field">
                  <label class="field__label" for="birth-mother">Mãe</label>
                  <select id="birth-mother" v-model="form.mother" class="select" :disabled="loading || saving">
                    <option value="">Selecione a mãe...</option>
                    <option v-for="animal in animals" :key="animal.id" :value="String(animal.id)">
                      {{ animal.name || 'Sem nome' }} · #{{ animal.register_number }}
                    </option>
                  </select>
                </div>
                <div class="field">
                  <label class="field__label" for="birth-father">Pai</label>
                  <select id="birth-father" v-model="form.father" class="select" :disabled="loading || saving">
                    <option value="">Selecione o pai...</option>
                    <option v-for="bull in bulls" :key="bull.id" :value="String(bull.id)">
                      {{ bull.name || 'Sem nome' }} · #{{ bull.register_number }}
                    </option>
                  </select>
                </div>
              </template>
            </div>

            <div v-if="pendingLink" class="alert alert--warn" role="status">
              Nascimento {{ pendingLink.birthId }} criado, mas ainda não foi vinculado ao bovino.
              <button type="button" class="btn btn--sm" :disabled="saving" @click="retryLink">Tentar vincular</button>
            </div>

            <footer class="row row--between">
              <span class="text-muted">{{ animalsWithoutBirth.length }} bovino(s) sem nascimento vinculado</span>
              <button type="submit" class="btn btn--primary" :disabled="loading || saving || !ready">
                {{ saving ? 'Salvando...' : pendingLink ? 'Vínculo pendente' : 'Registrar nascimento' }}
              </button>
            </footer>
          </form>
        </section>

        <section class="card birth-list">
          <header class="card__head">
            <div>
              <h2 class="card__title">Nascimentos vinculados</h2>
              <p class="card__desc">Pesquise pelo nome ou número de registro para consultar um bovino.</p>
            </div>
          </header>
          <div class="card__body stack">
          <div class="field">
            <label class="field__label" for="birth-search">Pesquisar bovino</label>
            <input
              id="birth-search"
              v-model.trim="birthSearch"
              class="input"
              type="search"
              placeholder="Nome ou número de registro"
              :disabled="loading"
            >
          </div>
          <div v-if="loading" class="loading"><span class="spinner" aria-hidden="true"></span>Carregando nascimentos...</div>
          <div v-else-if="!birthSearch" class="empty">
            <AppIcon name="search" :size="28" />
            <p class="empty__desc">Informe um nome ou número de registro para exibir os resultados.</p>
          </div>
          <div v-else-if="!filteredLinkedBirths.length" class="empty">
            <AppIcon name="dna" :size="28" />
            <p class="empty__desc">Nenhum nascimento vinculado encontrado para essa pesquisa.</p>
          </div>
          <div v-else class="table-wrap">
            <table class="table">
              <thead>
                <tr><th>Bovino</th><th>Data</th><th>Peso</th><th>ECC</th><th>Ocorrência</th><th>Mãe</th><th>Pai</th></tr>
              </thead>
              <tbody>
                <tr v-for="item in filteredLinkedBirths" :key="item.animal.id">
                  <td class="cell-strong truncate">{{ item.animal.name }} <span class="mono">#{{ item.animal.register_number }}</span></td>
                  <td class="mono nowrap">{{ formatDate(item.birth.date) }}</td>
                  <td class="mono">{{ item.birth.weight }} kg</td>
                  <td class="mono">{{ item.birth.ecc ?? '—' }}</td>
                  <td>{{ occurrenceName(item.birth.occurrence) }}</td>
                  <td>{{ parentName(item.birth.mother || item.insemination?.mother, animals) }}</td>
                  <td>{{ parentName(item.birth.father || item.insemination?.father, bulls) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          </div>
        </section>
      </div>

      <div
        v-if="activeTab === 'genealogy'"
        id="panel-genealogy"
        class="genealogy__layout"
        :class="{ 'genealogy__layout--single': loading || !selectedAnimal }"
        role="tabpanel"
        aria-labelledby="tab-genealogy"
        tabindex="0"
      >
        <section class="card" aria-labelledby="genealogy-tree-title">
          <header class="card__head genealogy-card__head">
            <div>
              <h2 id="genealogy-tree-title" class="card__title">Árvore genealógica</h2>
              <p class="card__desc">Até os bisavós. Selecione uma vaca da árvore para consultar a ascendência dela.</p>
            </div>
            <div class="field genealogy-card__select">
              <label class="field__label" for="genealogy-animal">Animal</label>
              <select id="genealogy-animal" v-model="selectedAnimalId" class="select" :disabled="loading || !animals.length">
                <option value="">Selecione um bovino...</option>
                <option v-for="animal in animals" :key="animal.id" :value="String(animal.id)">
                  {{ animal.name || 'Sem nome' }} · #{{ animal.register_number }}
                </option>
              </select>
            </div>
          </header>

          <div v-if="loading" class="loading">
            <span class="spinner" aria-hidden="true"></span>
            Carregando ascendência...
          </div>
          <div v-else-if="!animals.length" class="empty">
            <AppIcon name="dna" :size="28" />
            <p class="empty__title">Nenhum bovino disponível</p>
            <p class="empty__desc">Cadastre animais para consultar a genealogia.</p>
          </div>
          <div v-else-if="!selectedAnimal" class="empty genealogy-card__empty">
            <AppIcon name="dna" :size="28" />
            <p class="empty__title">Selecione um animal</p>
            <p class="empty__desc">A árvore será montada com os vínculos de ascendência registrados.</p>
          </div>
          <template v-else>
            <div class="card__body">
              <div class="genealogy__canvas" role="group" :aria-label="`Árvore genealógica de ${selectedAnimal.name || 'animal selecionado'}`">
                <section
                  v-for="generation in treeRows"
                  :key="generation.label"
                  class="genealogy__generation"
                  :aria-label="generation.label"
                >
                  <h4 class="visually-hidden">{{ generation.label }}</h4>
                  <div class="genealogy__nodes">
                    <div
                      v-for="(node, index) in generation.nodes"
                      :key="node.key"
                      class="genealogy__cell"
                      :class="{
                        'has-parent': node.generation > 0,
                        'has-children': node.generation < 3,
                        'is-first': index % 2 === 0,
                      }"
                      :style="{ gridColumn: `span ${node.columnSpan}` }"
                    >
                      <button
                        type="button"
                        class="genealogy__node"
                        :class="{
                          'genealogy__node--root': node.generation === 0,
                          'genealogy__node--missing': !node.animal,
                          'genealogy__node--cycle': node.cycle,
                          'genealogy__node--current': node.animal && String(node.animal.id) === selectedAnimalId,
                        }"
                        :title="node.missingReason || undefined"
                        :disabled="!node.animal || node.animal.placeholder || node.kind !== 'cow' || String(node.animal.id) === selectedAnimalId"
                        :aria-label="node.cycle
                          ? `${node.relationship}: ciclo de parentesco detectado para ${node.animal.name || 'animal sem nome'}, brinco ${node.animal.register_number}.`
                          : node.animal
                          ? `${node.relationship}: ${node.animal.name || 'Sem nome'}, brinco ${node.animal.register_number}.${node.animal.placeholder ? ' Registro genealógico sem ficha operacional.' : node.kind === 'cow' ? ' Consultar esta vaca.' : ' Ascendência do touro indisponível.'}`
                          : `${node.relationship}: ${node.missingReason}`"
                        @click="selectedAnimalId = String(node.animal.id)"
                      >
                        <span class="genealogy__who">{{ node.animal?.name || 'Não cadastrado' }}</span>
                        <span class="genealogy__rel">{{ relacaoCurta(node) }}</span>
                        <small v-if="node.cycle">Ciclo de parentesco</small>
                        <small v-else-if="node.animal" class="mono">#{{ node.animal.register_number }}</small>
                      </button>
                      <span v-if="node.generation < 3" class="genealogy__stem" aria-hidden="true"></span>
                    </div>
                  </div>
                </section>
              </div>
            </div>
            <footer class="card__foot genealogy__foot">
              <span class="genealogy__legend">
                <span class="genealogy__swatch"></span>Cadastrado
                <span class="genealogy__swatch genealogy__swatch--missing"></span>Não cadastrado
              </span>
              <span class="badge">{{ ascendentesConhecidos }} de 14 ascendentes</span>
            </footer>
          </template>
        </section>

        <div v-if="!loading && selectedAnimal" class="stack genealogy__side">
          <div class="card">
            <dl class="card__body kv">
              <div class="kv__row"><dt class="kv__key">Brinco</dt><dd class="kv__val mono">#{{ selectedAnimal.register_number }}</dd></div>
              <div class="kv__row"><dt class="kv__key">Nascimento</dt><dd class="kv__val">{{ selectedBirth ? formatDate(selectedBirth.date) : 'Não informado' }}</dd></div>
              <div class="kv__row"><dt class="kv__key">Tipo</dt><dd class="kv__val">{{ selectedBirth ? occurrenceName(selectedBirth.occurrence) : 'Não informado' }}</dd></div>
              <div class="kv__row"><dt class="kv__key">Peso ao nascer</dt><dd class="kv__val">{{ selectedBirth ? `${selectedBirth.weight} kg` : 'Não informado' }}</dd></div>
              <div class="kv__row"><dt class="kv__key">ECC no parto</dt><dd class="kv__val mono">{{ selectedBirth?.ecc ?? 'Não informado' }}</dd></div>
            </dl>
          </div>
          <p v-if="!selectedBirth" class="alert alert--info" role="status">
            <AppIcon name="info" :size="16" />
            <span>Não há nascimento vinculado a este bovino. Registre-o na aba Nascimento.</span>
          </p>
          <p class="alert" :class="ascendentesAusentes ? 'alert--warn' : 'alert--info'" role="status">
            <AppIcon name="info" :size="16" />
            <span>
              {{ ascendentesAusentes
                ? `Ascendência incompleta: ${ascendentesAusentes} vínculo(s) não informado(s) ou indisponível(is). A ausência de dados não confirma que um cruzamento seja seguro.`
                : 'A árvore combina os brincos genealógicos importados com vínculos de nascimento e inseminação.' }}
            </span>
          </p>
        </div>
      </div>

    </div>
  </AppShell>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';
import api from '@/services/api';
import AppShell from '@/components/layout/AppShell.vue';
import AppIcon from '@/components/ui/AppIcon.vue';
import AppTabs from '@/components/ui/AppTabs.vue';
import PageHeader from '@/components/layout/PageHeader.vue';
import { painelDoPapel } from '@/services/auth';
import { idRelacao } from '@/utils/animalMovementUtils';
import { apiErrorMessage } from '@/utils/apiError';

const painel = computed(() => painelDoPapel());
const tituloPagina = computed(() =>
  activeTab.value === 'genealogy' && selectedAnimal.value
    ? `Genealogia — ${selectedAnimal.value.name || 'Sem nome'}`
    : 'Nascimento e genealogia'
);
const descricaoPagina = computed(() =>
  activeTab.value === 'genealogy'
    ? 'Ascendência registrada até o bisavô, com vínculos de nascimento e brincos genealógicos.'
    : 'Registre nascimentos e consulte a ascendência direta disponível na API.'
);

// Nos cartões pequenos da árvore, "Bisavô — pai do avô paterno" vira só "Bisavô".
function relacaoCurta(node) {
  return node.generation === 3 ? node.relationship.split(' — ')[0] : node.relationship;
}
const animals = ref([]);
const births = ref([]);
const occurrences = ref([]);
const inseminations = ref([]);
const bulls = ref([]);
const loading = ref(true);
const saving = ref(false);
const error = ref('');
const notice = ref('');
const pendingLink = ref(null);
const selectedAnimalId = ref('');
const activeTab = ref('birth');
const genealogyTabs = [
  { id: 'birth', label: 'Nascimento', icon: 'animal' },
  { id: 'genealogy', label: 'Árvore genealógica', icon: 'dna' },
];
const directParents = ref(false);
const birthSearch = ref('');

function todayIso() {
  const date = new Date();
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

const form = ref({ animalId: '', occurrence: '', date: todayIso(), weight: '', ecc: '', insemination: '', mother: '', father: '' });
const ready = computed(() => Boolean(
  form.value.animalId
  && form.value.occurrence
  && form.value.date
  && form.value.weight !== ''
  && Number(form.value.weight) >= 0
));
const animalsWithoutBirth = computed(() => animals.value.filter((animal) => !animal.birth));
const selectedAnimal = computed(() =>
  animals.value.find((animal) => String(animal.id) === selectedAnimalId.value) || null
);
const selectedBirth = computed(() => {
  const birthId = idRelacao(selectedAnimal.value?.birth);
  return births.value.find((item) => String(item.id) === String(birthId)) || null;
});

const ancestorsByRelationship = {
  F: 'Pai',
  M: 'Mãe',
  FF: 'Avô paterno',
  FM: 'Avó paterna',
  MF: 'Avô materno',
  MM: 'Avó materna',
};

function relationshipName(path) {
  if (ancestorsByRelationship[path]) return ancestorsByRelationship[path];
  const grandparentGender = path[1] === 'F' ? 'avô' : 'avó';
  const grandparentSide = path[0] === 'F'
    ? (grandparentGender === 'avó' ? 'paterna' : 'paterno')
    : (grandparentGender === 'avó' ? 'materna' : 'materno');
  const grandparent = `${grandparentGender} ${grandparentSide}`;
  const parentOfGrandparent = path.endsWith('F') ? 'pai' : 'mãe';
  const relation = `${parentOfGrandparent} ${grandparentGender === 'avó' ? 'da' : 'do'} ${grandparent}`;
  const greatGrandparent = path.endsWith('F') ? 'Bisavô' : 'Bisavó';
  return `${greatGrandparent} — ${relation}`;
}

const genealogyFieldByPath = {
  F: 'brinco_pai',
  M: 'brinco_mae',
  FF: 'brinco_avo_paterno',
  FM: 'brinco_avo_paterna',
  MF: 'brinco_avo_materno',
  MM: 'brinco_avo_materna',
  FFF: 'brinco_bisavo_pai_avo_paterno',
  FFM: 'brinco_bisavo_mae_avo_paterno',
  FMF: 'brinco_bisavo_pai_avo_paterna',
  FMM: 'brinco_bisavo_mae_avo_paterna',
  MFF: 'brinco_bisavo_pai_avo_materno',
  MFM: 'brinco_bisavo_mae_avo_materno',
  MMF: 'brinco_bisavo_pai_avo_materna',
  MMM: 'brinco_bisavo_mae_avo_materna',
};

function positiveTag(value) {
  const tag = Number(value);
  return Number.isInteger(tag) && tag > 0 ? tag : null;
}

function genealogyTagsFromAnimal(animal) {
  return Object.fromEntries(
    Object.entries(genealogyFieldByPath)
      .map(([path, field]) => [path, positiveTag(animal?.[field])])
      .filter(([, tag]) => tag !== null)
  );
}

function findAncestorByTag(tag, kind) {
  const registerNumber = positiveTag(tag);
  if (registerNumber === null) return null;
  const records = kind === 'cow' ? animals.value : bulls.value;
  return records.find((item) => Number(item.register_number) === registerNumber) || {
    id: null,
    name: 'Registro genealógico',
    register_number: registerNumber,
    placeholder: true,
  };
}

function findAncestor(
  animal,
  kind,
  relationship,
  path,
  generation,
  parentError = '',
  ancestorIds = [],
  genealogyTags = {},
) {
  const animalIdentity = animal?.id ?? animal?.register_number;
  const animalKey = animal ? `${kind}:${animalIdentity}` : null;
  const cycle = animalKey ? ancestorIds.includes(animalKey) : false;
  const node = {
    key: path || 'root',
    animal,
    kind,
    relationship,
    generation,
    columnSpan: 8 / (2 ** generation),
    missingReason: cycle ? 'Ciclo de parentesco detectado' : animal ? '' : parentError,
    cycle,
    children: [],
  };
  if (generation === 3) return node;

  if (cycle) {
    const reason = 'Ascendência não expandida por vínculo circular';
    node.children = [
      findAncestor(null, 'bull', relationshipName(`${path}F`), `${path}F`, generation + 1, reason, ancestorIds),
      findAncestor(null, 'cow', relationshipName(`${path}M`), `${path}M`, generation + 1, reason, ancestorIds),
    ];
    return node;
  }

  const nextAncestorIds = animalKey ? [...ancestorIds, animalKey] : ancestorIds;
  let fatherFromBirth = null;
  let motherFromBirth = null;
  let missingReason = parentError || 'Ascendência não disponível';

  if (animal && kind === 'cow' && !animal.placeholder) {
    const birthId = idRelacao(animal.birth);
    const birth = births.value.find((item) => String(item.id) === String(birthId));
    const inseminationId = idRelacao(birth?.insemination);
    const insemination = inseminations.value.find(
      (item) => String(item.id) === String(inseminationId)
    );
    missingReason = !birth
      ? 'Vínculo de nascimento ausente'
      : !insemination && !birth.mother && !birth.father
        ? 'Pais não informados'
        : 'Ascendente não encontrado';
    const fatherId = idRelacao(birth?.father) ?? idRelacao(insemination?.father);
    const motherId = idRelacao(birth?.mother) ?? idRelacao(insemination?.mother);
    fatherFromBirth = bulls.value.find(
      (item) => String(item.id) === String(fatherId)
    ) || null;
    motherFromBirth = animals.value.find(
      (item) => String(item.id) === String(motherId)
    ) || null;
  }

  const fatherTagPath = `${path}F`;
  const motherTagPath = `${path}M`;
  const fatherTag = positiveTag(genealogyTags[fatherTagPath])
    ?? positiveTag(animal?.brinco_pai);
  const motherTag = positiveTag(genealogyTags[motherTagPath])
    ?? positiveTag(animal?.brinco_mae);
  const father = findAncestorByTag(fatherTag, 'bull') || fatherFromBirth;
  const mother = findAncestorByTag(motherTag, 'cow') || motherFromBirth;

  node.children = [
    findAncestor(
      father,
      'bull',
      relationshipName(fatherTagPath),
      fatherTagPath,
      generation + 1,
      father ? '' : missingReason,
      nextAncestorIds,
      genealogyTags,
    ),
    findAncestor(
      mother,
      'cow',
      relationshipName(motherTagPath),
      motherTagPath,
      generation + 1,
      mother ? '' : missingReason,
      nextAncestorIds,
      genealogyTags,
    ),
  ];
  return node;
}

const treeRows = computed(() => {
  if (!selectedAnimal.value) return [];
  const root = findAncestor(
    selectedAnimal.value,
    'cow',
    'Animal',
    '',
    0,
    '',
    [],
    genealogyTagsFromAnimal(selectedAnimal.value),
  );
  const labels = ['Animal', 'Pais', 'Avós', 'Bisavós'];
  const rows = [];
  let generationNodes = [root];
  for (let generation = 0; generation < labels.length; generation += 1) {
    rows.push({ label: labels[generation], nodes: generationNodes });
    generationNodes = generationNodes.flatMap((node) => node.children);
  }
  return rows;
});

const ascendentesConhecidos = computed(() =>
  treeRows.value.slice(1).flatMap((generation) => generation.nodes).filter((node) => node.animal && !node.cycle).length
);
const ascendentesAusentes = computed(() => 14 - ascendentesConhecidos.value);

const linkedBirths = computed(() => animals.value.flatMap((animal) => {
  const birthId = idRelacao(animal.birth);
  if (!birthId) return [];
  const birth = births.value.find((item) => String(item.id) === String(birthId));
  if (!birth) return [];
  const inseminationId = idRelacao(birth.insemination);
  return [{
    animal,
    birth,
    insemination: inseminations.value.find((item) => String(item.id) === String(inseminationId)) || null,
  }];
}));
const filteredLinkedBirths = computed(() => {
  const query = birthSearch.value.toLocaleLowerCase('pt-BR');
  if (!query) return [];
  return linkedBirths.value.filter(({ animal }) =>
    `${animal.name || ''} ${animal.register_number || ''}`.toLocaleLowerCase('pt-BR').includes(query)
  );
});

function listFromResponse(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  throw new Error('A API retornou um formato de lista inesperado.');
}

function formatDate(value) {
  if (!value) return '—';
  return new Date(`${value}T00:00:00`).toLocaleDateString('pt-BR');
}

function occurrenceName(id) {
  return occurrences.value.find((item) => String(item.id) === String(idRelacao(id)))?.description || '—';
}

function parentName(id, list) {
  const parent = list.find((item) => String(item.id) === String(idRelacao(id)));
  return parent ? `${parent.name} · #${parent.register_number}` : 'Não informado';
}

function inseminationLabel(item) {
  return `Inseminação #${item.id} · ${formatDate(item.date)}`;
}

async function linkBirth(animalId, birthId) {
  await api.patch(`animals/${animalId}/`, { birth: birthId });
}

async function saveBirth() {
  if (!ready.value || saving.value || pendingLink.value) return;
  saving.value = true;
  error.value = '';
  notice.value = '';
  try {
    const response = await api.post('births/', {
      date: form.value.date,
      weight: Number(form.value.weight),
      ecc: form.value.ecc !== '' && form.value.ecc !== null ? Number(form.value.ecc) : null,
      occurrence: Number(form.value.occurrence),
      insemination: !directParents.value && form.value.insemination ? Number(form.value.insemination) : null,
      mother: directParents.value && form.value.mother ? Number(form.value.mother) : null,
      father: directParents.value && form.value.father ? Number(form.value.father) : null,
    });
    const birthId = response.data?.id;
    if (!birthId) throw new Error('O nascimento foi criado, mas a API não retornou o identificador.');
    try {
      await linkBirth(Number(form.value.animalId), birthId);
      form.value = { animalId: '', occurrence: '', date: todayIso(), weight: '', ecc: '', insemination: '', mother: '', father: '' };
      directParents.value = false;
      await loadData();
    } catch (linkError) {
      pendingLink.value = { animalId: Number(form.value.animalId), birthId };
      notice.value = `O nascimento #${birthId} foi criado, mas o vínculo ao bovino falhou. Use “Tentar vincular”; não envie o formulário novamente.`;
      error.value = apiErrorMessage(linkError, 'Não foi possível vincular o nascimento ao bovino.');
    }
  } catch (saveError) {
    console.error('Erro ao registrar nascimento:', saveError);
    error.value = apiErrorMessage(saveError, 'Não foi possível registrar o nascimento.');
  } finally {
    saving.value = false;
  }
}

function toggleDirectParents() {
  if (directParents.value) {
    form.value.insemination = '';
  } else {
    form.value.mother = '';
    form.value.father = '';
  }
}

async function retryLink() {
  if (!pendingLink.value || saving.value) return;
  saving.value = true;
  error.value = '';
  try {
    await linkBirth(pendingLink.value.animalId, pendingLink.value.birthId);
    pendingLink.value = null;
    notice.value = '';
    form.value = { animalId: '', occurrence: '', date: todayIso(), weight: '', insemination: '', mother: '', father: '' };
    directParents.value = false;
    await loadData();
  } catch (linkError) {
    console.error('Erro ao vincular nascimento:', linkError);
    error.value = apiErrorMessage(linkError, 'Não foi possível vincular o nascimento ao bovino.');
  } finally {
    saving.value = false;
  }
}

async function loadData() {
  loading.value = true;
  error.value = '';
  try {
    const [animalsResponse, birthsResponse, occurrencesResponse, inseminationsResponse, bullsResponse] = await Promise.all([
      api.getAnimals(),
      api.get('births/'),
      api.get('birth_occurrences/'),
      api.get('inseminations/'),
      api.get('bulls/'),
    ]);
    animals.value = listFromResponse(animalsResponse.data);
    births.value = listFromResponse(birthsResponse.data);
    occurrences.value = listFromResponse(occurrencesResponse.data);
    inseminations.value = listFromResponse(inseminationsResponse.data);
    bulls.value = listFromResponse(bullsResponse.data);
  } catch (loadError) {
    console.error('Erro ao carregar dados de nascimento e genealogia:', loadError);
    error.value = apiErrorMessage(loadError, 'Não foi possível carregar os dados de nascimento e genealogia.');
  } finally {
    loading.value = false;
  }
}

onMounted(loadData);
</script>

<style scoped>
.birth-list { margin-top: 20px; }
.birth-genealogy__tabs { margin-bottom: 18px; }
.birth-genealogy__direct-toggle { display: flex; align-items: center; gap: 9px; color: var(--text-2); font-size: var(--fs-sm); }
.row--between { justify-content: space-between; flex-wrap: wrap; }
.genealogy__layout {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(240px, 1fr);
  gap: 16px;
  align-items: start;
}
.genealogy__layout--single { grid-template-columns: minmax(0, 1fr); }
.genealogy-card__head { align-items: flex-end; gap: 20px; }
.genealogy-card__select { width: min(280px, 100%); margin: 0; }
.genealogy-card__empty { padding: 30px 20px; }
.genealogy__side { min-width: 0; }

/* Árvore: cada geração é uma linha; hastes ligam filhos aos pais. */
.genealogy__canvas {
  --tree-gap: 8px;
  --tree-stem: 14px;
  overflow-x: auto;
  padding: 4px 2px 10px;
}
.genealogy__generation + .genealogy__generation { margin-top: calc(var(--tree-stem) * 2); }
.genealogy__nodes {
  display: grid;
  grid-template-columns: repeat(8, minmax(78px, 1fr));
  gap: var(--tree-gap);
  min-width: 700px;
}
.genealogy__cell {
  position: relative;
  display: flex;
  min-width: 0;
  flex-direction: column;
  align-items: center;
}
.genealogy__cell.has-parent::before {
  content: '';
  position: absolute;
  top: calc(var(--tree-stem) * -1);
  left: 50%;
  width: 1px;
  height: var(--tree-stem);
  background: var(--line-strong);
}
.genealogy__cell.has-parent.is-first::after {
  content: '';
  position: absolute;
  top: calc(var(--tree-stem) * -1);
  left: 50%;
  width: calc(100% + var(--tree-gap));
  height: 1px;
  background: var(--line-strong);
}
.genealogy__stem {
  position: absolute;
  top: 100%;
  left: 50%;
  width: 1px;
  height: var(--tree-stem);
  background: var(--line-strong);
}

.genealogy__node {
  display: flex;
  flex: 1;
  width: 100%;
  max-width: 170px;
  min-width: 0;
  min-height: 64px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  padding: 10px 8px;
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  background: var(--surface);
  color: var(--text);
  text-align: center;
  cursor: pointer;
  transition: border-color var(--dur) var(--ease), background var(--dur) var(--ease);
}
.genealogy__node:hover:not(:disabled) {
  border-color: var(--accent);
  background: var(--accent-soft);
}
.genealogy__node:focus-visible { outline: none; box-shadow: var(--focus-ring); }
.genealogy__node:disabled { cursor: default; }
.genealogy__node--root,
.genealogy__node--current {
  border-color: var(--accent-line);
  background: var(--accent-soft);
}
.genealogy__node--missing {
  border-style: dashed;
  color: var(--text-3);
}
.genealogy__node--cycle {
  border-color: var(--warn-line);
  background: var(--warn-soft);
}
.genealogy__who {
  max-width: 100%;
  overflow-wrap: anywhere;
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 1.3;
  color: var(--text);
}
.genealogy__node--missing .genealogy__who { color: var(--text-3); font-weight: 500; }
.genealogy__rel {
  color: var(--text-3);
  font-size: var(--fs-xs);
  letter-spacing: 0.03em;
  line-height: 1.25;
  text-transform: uppercase;
}
.genealogy__node small {
  color: var(--text-3);
  font-size: var(--fs-xs);
  line-height: 1.3;
}

.genealogy__foot { justify-content: space-between; flex-wrap: wrap; }
.genealogy__legend {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
  font-size: var(--fs-xs);
}
.genealogy__swatch {
  width: 12px;
  height: 12px;
  border: 1px solid var(--accent-line);
  border-radius: var(--r-sm);
  background: var(--accent-soft);
}
.genealogy__swatch--missing {
  margin-left: 10px;
  border: 1px dashed var(--line-strong);
  background: transparent;
}

@media (max-width: 900px) {
  .bg-kpis { grid-template-columns: 1fr; }
  .genealogy__layout { grid-template-columns: 1fr; }
  .genealogy__side { order: -1; }
}
@media (max-width: 600px) {
  .genealogy-card__head { align-items: stretch; flex-direction: column; }
  .genealogy-card__select { width: 100%; }
}

.bg-kpis {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}

.bg-kpi {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: var(--r-lg);
  background: var(--surface);
  box-shadow: var(--shadow-card);
}

.bg-kpi__icon {
  display: grid;
  width: 40px;
  height: 40px;
  flex: none;
  place-items: center;
  border-radius: 11px;
}

.bg-kpi__icon--accent { background: var(--accent-soft); color: var(--accent); }
.bg-kpi__icon--warn { background: var(--warn-soft); color: var(--warn); }
.bg-kpi__icon--info { background: var(--info-soft); color: var(--info); }

.bg-kpi small {
  display: block;
  color: var(--text-3);
  font-size: var(--fs-xs);
}

.bg-kpi strong {
  display: block;
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: var(--fs-xl);
  font-weight: 600;
}
</style>