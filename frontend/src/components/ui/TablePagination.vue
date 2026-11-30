<template>
  <nav v-if="totalItens > 0" class="table-pagination" aria-label="Paginação da tabela">
    <span class="table-pagination__info">
      Mostrando <strong>{{ inicio }}–{{ fim }}</strong> de <strong>{{ totalItens }}</strong>
    </span>

    <div class="table-pagination__controls">
      <label class="table-pagination__size">
        <span class="visually-hidden">Itens por página</span>
        <select
          :value="pageSize"
          class="select table-pagination__select"
          @change="$emit('update:pageSize', Number($event.target.value))"
        >
          <option v-for="op in opcoes" :key="op" :value="op">{{ op }} / pág.</option>
        </select>
      </label>

      <div class="table-pagination__nav">
        <button
          type="button"
          class="btn btn--sm"
          :disabled="page <= 1"
          aria-label="Página anterior"
          @click="$emit('update:page', page - 1)"
        >
          Anterior
        </button>
        <span class="table-pagination__page mono">{{ page }} / {{ totalPaginas }}</span>
        <button
          type="button"
          class="btn btn--sm"
          :disabled="page >= totalPaginas"
          aria-label="Próxima página"
          @click="$emit('update:page', page + 1)"
        >
          Próxima
        </button>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  page: { type: Number, required: true },
  pageSize: { type: Number, required: true },
  totalItens: { type: Number, required: true },
  totalPaginas: { type: Number, required: true },
  opcoes: { type: Array, default: () => [10, 15, 30, 50] },
});

defineEmits(['update:page', 'update:pageSize']);

const inicio = computed(() => (props.page - 1) * props.pageSize + 1);
const fim = computed(() => Math.min(props.page * props.pageSize, props.totalItens));
</script>

<style scoped>
.table-pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding: 12px 18px;
  border-top: 1px solid var(--line);
  background: var(--surface-2);
  font-size: var(--fs-sm);
  color: var(--text-2);
}

.table-pagination__controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.table-pagination__select {
  height: 28px;
  padding: 0 26px 0 8px;
  font-size: var(--fs-xs);
}

.table-pagination__nav {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.table-pagination__page {
  min-width: 48px;
  text-align: center;
  font-size: var(--fs-xs);
  color: var(--text-2);
}
</style>
