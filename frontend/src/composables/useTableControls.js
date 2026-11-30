import { computed, ref, watch } from 'vue';

/**
 * Composable reutilizável para ordenação por coluna e paginação client-side.
 *
 * @param {import('vue').Ref<Array>} sourceRef - Ref/computed com os itens já filtrados
 * @param {object} options
 * @param {string} [options.defaultSortKey=''] - Chave inicial de ordenação
 * @param {'asc'|'desc'} [options.defaultSortDir='asc'] - Direção inicial
 * @param {number} [options.defaultPageSize=15] - Itens por página
 * @param {Record<string, (item: any) => any>} [options.sortGetters={}] - Funções extratoras por coluna
 */
export function useTableControls(sourceRef, options = {}) {
  const {
    defaultSortKey = '',
    defaultSortDir = 'asc',
    defaultPageSize = 15,
    sortGetters = {},
  } = options;

  const sortKey = ref(defaultSortKey);
  const sortDir = ref(defaultSortDir);
  const page = ref(1);
  const pageSize = ref(defaultPageSize);

  function alternarOrdenacao(key) {
    if (sortKey.value === key) {
      sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc';
    } else {
      sortKey.value = key;
      sortDir.value = 'asc';
    }
    page.value = 1;
  }

  function valorOrdenacao(item, key) {
    if (typeof sortGetters[key] === 'function') {
      return sortGetters[key](item);
    }
    return item?.[key];
  }

  const ordenados = computed(() => {
    const lista = Array.isArray(sourceRef.value) ? [...sourceRef.value] : [];
    if (!sortKey.value) return lista;

    const fator = sortDir.value === 'asc' ? 1 : -1;
    return lista.sort((a, b) => {
      const va = valorOrdenacao(a, sortKey.value);
      const vb = valorOrdenacao(b, sortKey.value);

      if (va == null && vb == null) return 0;
      if (va == null) return 1;
      if (vb == null) return -1;

      if (typeof va === 'number' && typeof vb === 'number') {
        return (va - vb) * fator;
      }
      return String(va).localeCompare(String(vb), 'pt-BR', { numeric: true, sensitivity: 'base' }) * fator;
    });
  });

  const totalItens = computed(() => ordenados.value.length);
  const totalPaginas = computed(() => Math.max(1, Math.ceil(totalItens.value / pageSize.value)));

  watch([totalItens, pageSize], () => {
    if (page.value > totalPaginas.value) {
      page.value = totalPaginas.value;
    }
  });

  const paginados = computed(() => {
    const inicio = (page.value - 1) * pageSize.value;
    return ordenados.value.slice(inicio, inicio + pageSize.value);
  });

  function setaOrdenacao(key) {
    if (sortKey.value !== key) return '↕';
    return sortDir.value === 'asc' ? '↑' : '↓';
  }

  return {
    sortKey,
    sortDir,
    page,
    pageSize,
    totalItens,
    totalPaginas,
    ordenados,
    paginados,
    alternarOrdenacao,
    setaOrdenacao,
  };
}
