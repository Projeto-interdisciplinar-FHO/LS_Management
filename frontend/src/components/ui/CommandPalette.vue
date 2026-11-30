<template>
  <Teleport to="body">
    <div
      v-if="aberto"
      class="cmd-backdrop"
      @pointerdown.self="fechar"
    >
      <div
        class="cmd-dialog"
        role="dialog"
        aria-modal="true"
        aria-label="Busca rápida"
      >
        <div class="cmd-input-wrap">
          <AppIcon name="search" :size="18" class="cmd-input-icon" />
          <input
            ref="campoBusca"
            v-model="termo"
            type="search"
            class="cmd-input"
            placeholder="Buscar animal por brinco/nome ou ir para uma tela..."
            aria-label="Buscar animal ou tela"
            @keydown.down.prevent="moverSelecao(1)"
            @keydown.up.prevent="moverSelecao(-1)"
            @keydown.enter.prevent="executarSelecionado"
            @keydown.esc.prevent="fechar"
          >
          <kbd class="cmd-kbd">Esc</kbd>
        </div>

        <div class="cmd-results" role="listbox">
          <div v-if="carregandoAnimais && termo.trim()" class="cmd-hint">
            Carregando animais do rebanho...
          </div>

          <template v-if="resultados.length">
            <button
              v-for="(item, idx) in resultados"
              :key="item.key"
              type="button"
              role="option"
              class="cmd-item"
              :class="{ 'is-active': idx === indiceAtivo }"
              :aria-selected="idx === indiceAtivo"
              @mouseenter="indiceAtivo = idx"
              @click="executar(item)"
            >
              <span class="cmd-item__icon" :class="item.grupo === 'Animal' ? 'cmd-item__icon--animal' : ''">
                <AppIcon :name="item.icon" :size="16" />
              </span>
              <span class="cmd-item__copy">
                <strong>{{ item.titulo }}</strong>
                <small>{{ item.subtitulo }}</small>
              </span>
              <span class="cmd-item__tag">{{ item.grupo }}</span>
            </button>
          </template>

          <div v-else class="cmd-empty">
            <AppIcon name="search" :size="22" />
            <p>Nenhum resultado para "{{ termo }}".</p>
          </div>
        </div>

        <footer class="cmd-foot">
          <span><kbd>↑</kbd> <kbd>↓</kbd> navegar</span>
          <span><kbd>Enter</kbd> abrir</span>
          <span><kbd>Esc</kbd> fechar</span>
        </footer>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import AppIcon from '@/components/ui/AppIcon.vue';
import api from '@/services/api';

const props = defineProps({
  aberto: { type: Boolean, default: false },
});

const emit = defineEmits(['fechar']);

const router = useRouter();
const campoBusca = ref(null);
const termo = ref('');
const indiceAtivo = ref(0);
const animaisCache = ref([]);
const carregouAnimais = ref(false);
const carregandoAnimais = ref(false);

const TELAS = [
  { key: 'r-painel', titulo: 'Painel Principal', subtitulo: 'Visão geral da fazenda e indicadores', to: '/dashboard-adm', icon: 'chart', grupo: 'Tela', palavras: 'dashboard home inicio resumo' },
  { key: 'r-animais', titulo: 'Animais', subtitulo: 'Lista do rebanho e touros', to: '/animais', icon: 'animal', grupo: 'Tela', palavras: 'rebanho vacas bovinos touros brinco' },
  { key: 'r-novo-animal', titulo: 'Cadastrar animal', subtitulo: 'Novo bovino ou touro', to: '/animais/novo', icon: 'plus', grupo: 'Ação', palavras: 'novo animal cadastrar vaca touro' },
  { key: 'r-estabulos', titulo: 'Estábulos', subtitulo: 'Cadastro de estábulos / quadrantes', to: '/estabulos', icon: 'barn', grupo: 'Tela', palavras: 'quadrantes galpao lote' },
  { key: 'r-racas', titulo: 'Raças', subtitulo: 'Cadastro de raças bovinas', to: '/racas', icon: 'tag', grupo: 'Tela', palavras: 'holandesa jersey girolando' },
  { key: 'r-vacinas', titulo: 'Vacinas', subtitulo: 'Catálogo de vacinas', to: '/vacinas', icon: 'syringe', grupo: 'Tela', palavras: 'imunizacao sanidade' },
  { key: 'r-alimentos', titulo: 'Alimentos', subtitulo: 'Cadastro de dietas e insumos', to: '/dashboard-alimentacao', icon: 'feed', grupo: 'Tela', palavras: 'racao silagem nutricao' },
  { key: 'r-saude', titulo: 'Saúde & Vacinas', subtitulo: 'Agenda de vacinação do rebanho', to: '/saude', icon: 'syringe', grupo: 'Tela', palavras: 'doses atrasadas sanidade' },
  { key: 'r-inseminacoes', titulo: 'Inseminações', subtitulo: 'Registro reprodutivo e protocolos', to: '/inseminacoes', icon: 'dna', grupo: 'Tela', palavras: 'reproducao ia cio' },
  { key: 'r-analise-ia', titulo: 'Análise reprodutiva & IA', subtitulo: 'Validação de consanguinidade com Gemini', to: '/analise-reprodutiva', icon: 'chart', grupo: 'Tela', palavras: 'inteligencia artificial cruzamento genealogia' },
  { key: 'r-nascimentos', titulo: 'Nascimentos & genealogia', subtitulo: 'Partos e árvore genealógica', to: '/nascimento-genealogia', icon: 'animal', grupo: 'Tela', palavras: 'bezerro parto mae pai' },
  { key: 'r-ordenha', titulo: 'Ordenha (Produção)', subtitulo: 'Lançamento e gráfico de leite', to: '/lancamento-leite', icon: 'milk', grupo: 'Tela', palavras: 'leite litros producao' },
  { key: 'r-desenvolvimento', titulo: 'Desenvolvimento', subtitulo: 'Curva de crescimento e marcos 30d/60d/desmame', to: '/desenvolvimento', icon: 'chart', grupo: 'Tela', palavras: 'crescimento peso curva gmd desmame' },
  { key: 'r-pesagem', titulo: 'Pesagem', subtitulo: 'Lançamento rápido de peso', to: '/pesagem', icon: 'scale', grupo: 'Tela', palavras: 'balanca kg' },
  { key: 'r-alimentacao', titulo: 'Alimentação', subtitulo: 'Lançamento de alimentação diária', to: '/lancamento-alimentacao', icon: 'feed', grupo: 'Tela', palavras: 'trato dieta manejo' },
  { key: 'r-veterinario', titulo: 'Veterinário', subtitulo: 'Atendimentos e consultas clínicas', to: '/veterinario', icon: 'stethoscope', grupo: 'Tela', palavras: 'consulta clinica saude' },
  { key: 'r-exportar', titulo: 'Exportação / Importação', subtitulo: 'CSV personalizado e planilhas XLSX', to: '/exportar-animais', icon: 'download', grupo: 'Tela', palavras: 'csv xlsx excel planilha' },
  { key: 'r-relatorios', titulo: 'Relatórios', subtitulo: 'Consolidação por animal ou rebanho', to: '/relatorios', icon: 'report', grupo: 'Tela', palavras: 'indicadores resumo' },
  { key: 'r-usuarios', titulo: 'Usuários', subtitulo: 'Gestão de contas e perfis', to: '/usuarios', icon: 'users', grupo: 'Tela', palavras: 'admin operador conta' },
];

async function carregarAnimaisSeNecessario() {
  if (carregouAnimais.value || carregandoAnimais.value) return;
  carregandoAnimais.value = true;
  try {
    const res = await api.getAnimals();
    const lista = Array.isArray(res.data) ? res.data : (res.data?.results || []);
    animaisCache.value = lista;
    carregouAnimais.value = true;
  } catch {
    // silencioso — ainda permite navegar pelas telas
  } finally {
    carregandoAnimais.value = false;
  }
}

const resultados = computed(() => {
  const q = termo.value.trim().toLowerCase();
  if (!q) {
    return TELAS.slice(0, 8);
  }

  const animais = animaisCache.value
    .filter((a) => (
      String(a.name || '').toLowerCase().includes(q)
      || String(a.register_number || '').toLowerCase().includes(q)
    ))
    .slice(0, 6)
    .map((a) => ({
      key: `a-${a.id}`,
      titulo: `${a.name || 'Sem nome'} · #${a.register_number}`,
      subtitulo: 'Abrir ficha completa do animal',
      to: `/animal/${a.id}`,
      icon: 'animal',
      grupo: 'Animal',
    }));

  const telas = TELAS.filter((t) => (
    t.titulo.toLowerCase().includes(q)
    || t.subtitulo.toLowerCase().includes(q)
    || t.palavras.includes(q)
  )).slice(0, 6);

  return [...animais, ...telas];
});

watch(() => props.aberto, async (valor) => {
  if (valor) {
    termo.value = '';
    indiceAtivo.value = 0;
    carregarAnimaisSeNecessario();
    await nextTick();
    campoBusca.value?.focus();
  }
});

watch(resultados, () => {
  indiceAtivo.value = 0;
});

function moverSelecao(delta) {
  if (!resultados.value.length) return;
  const total = resultados.value.length;
  indiceAtivo.value = (indiceAtivo.value + delta + total) % total;
}

function executar(item) {
  if (!item?.to) return;
  emit('fechar');
  router.push(item.to);
}

function executarSelecionado() {
  const item = resultados.value[indiceAtivo.value];
  if (item) executar(item);
}

function fechar() {
  emit('fechar');
}
</script>

<style scoped>
.cmd-backdrop {
  position: fixed;
  inset: 0;
  z-index: 350;
  display: grid;
  place-items: start center;
  padding: min(12vh, 96px) 16px 24px;
  background: rgba(15, 20, 16, 0.52);
  backdrop-filter: blur(4px);
}

.cmd-dialog {
  width: min(580px, 100%);
  overflow: hidden;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-lg);
  background: var(--surface);
  box-shadow: var(--shadow-lg);
}

.cmd-input-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 13px 16px;
  border-bottom: 1px solid var(--line);
}

.cmd-input-icon { color: var(--text-3); flex: none; }

.cmd-input {
  flex: 1;
  min-width: 0;
  border: 0;
  background: transparent;
  color: var(--text);
  font-size: var(--fs-lg);
  outline: none;
}

.cmd-input::placeholder { color: var(--text-3); }

.cmd-kbd,
.cmd-foot kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 22px;
  padding: 0 6px;
  border: 1px solid var(--line-strong);
  border-radius: var(--r-sm);
  background: var(--surface-2);
  color: var(--text-2);
  font-family: var(--font-mono);
  font-size: 11px;
}

.cmd-results {
  max-height: 360px;
  overflow-y: auto;
  padding: 8px;
}

.cmd-hint {
  padding: 8px 12px;
  color: var(--text-3);
  font-size: var(--fs-xs);
}

.cmd-item {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px 12px;
  border: 0;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text);
  text-align: left;
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease);
}

.cmd-item.is-active {
  background: var(--accent-soft);
}

.cmd-item__icon {
  display: grid;
  width: 34px;
  height: 34px;
  flex: none;
  place-items: center;
  border-radius: var(--r);
  background: var(--surface-3);
  color: var(--text-2);
}

.cmd-item.is-active .cmd-item__icon,
.cmd-item__icon--animal {
  background: var(--accent-soft);
  color: var(--accent);
}

.cmd-item__copy {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 1px;
}

.cmd-item__copy strong {
  font-size: var(--fs-md);
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cmd-item__copy small {
  color: var(--text-3);
  font-size: var(--fs-xs);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cmd-item__tag {
  flex: none;
  padding: 2px 8px;
  border-radius: var(--r-full);
  background: var(--surface-3);
  color: var(--text-2);
  font-size: 11px;
  font-weight: 600;
}

.cmd-empty {
  display: grid;
  place-items: center;
  gap: 8px;
  padding: 28px 16px;
  color: var(--text-3);
  text-align: center;
  font-size: var(--fs-sm);
}

.cmd-foot {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  padding: 10px 16px;
  border-top: 1px solid var(--line);
  background: var(--surface-2);
  color: var(--text-3);
  font-size: var(--fs-xs);
}

.cmd-foot span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
</style>
