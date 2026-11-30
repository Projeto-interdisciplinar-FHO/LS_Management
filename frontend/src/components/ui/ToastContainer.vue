<template>
  <Teleport to="body">
    <div
      class="toast-stack"
      role="region"
      aria-label="Notificações do sistema"
      aria-live="polite"
    >
      <TransitionGroup name="toast">
        <div
          v-for="item in toastState.itens"
          :key="item.id"
          class="toast"
          :class="`toast--${item.tipo}`"
          :role="item.tipo === 'danger' ? 'alert' : 'status'"
        >
          <span class="toast__icon" aria-hidden="true">
            <AppIcon :name="iconeDoTipo(item.tipo)" :size="17" />
          </span>
          <div class="toast__body">
            <strong v-if="item.titulo" class="toast__title">{{ item.titulo }}</strong>
            <p class="toast__msg">{{ item.mensagem }}</p>
          </div>
          <button
            type="button"
            class="toast__close"
            aria-label="Fechar notificação"
            @click="removerToast(item.id)"
          >
            <AppIcon name="close" :size="14" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue';
import { removerToast, toastState } from '@/services/toast';

function iconeDoTipo(tipo) {
  if (tipo === 'ok') return 'check-circle';
  if (tipo === 'danger' || tipo === 'warn') return 'alert';
  return 'info';
}
</script>

<style scoped>
.toast-stack {
  position: fixed;
  right: 20px;
  bottom: 20px;
  z-index: 400;
  display: grid;
  gap: 10px;
  width: min(380px, calc(100vw - 28px));
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 13px 14px;
  border: 1px solid var(--line);
  border-left-width: 4px;
  border-radius: var(--r-md);
  background: var(--surface);
  color: var(--text);
  box-shadow: var(--shadow-lg);
  pointer-events: auto;
}

.toast--ok { border-left-color: var(--ok); }
.toast--danger { border-left-color: var(--danger); }
.toast--warn { border-left-color: var(--warn); }
.toast--info { border-left-color: var(--info); }

.toast__icon {
  display: grid;
  place-items: center;
  flex: none;
  margin-top: 1px;
}
.toast--ok .toast__icon { color: var(--ok); }
.toast--danger .toast__icon { color: var(--danger); }
.toast--warn .toast__icon { color: var(--warn); }
.toast--info .toast__icon { color: var(--info); }

.toast__body { flex: 1; min-width: 0; }
.toast__title { display: block; font-size: var(--fs-sm); font-weight: 600; margin-bottom: 2px; }
.toast__msg { font-size: var(--fs-sm); color: var(--text-2); line-height: 1.45; }

.toast__close {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  flex: none;
  padding: 0;
  border: 0;
  border-radius: var(--r-sm);
  background: transparent;
  color: var(--text-3);
}
.toast__close:hover { background: var(--surface-3); color: var(--text); }

.toast-enter-active,
.toast-leave-active {
  transition: opacity 180ms var(--ease), transform 180ms var(--ease);
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(10px) scale(0.98);
}

@media (max-width: 560px) {
  .toast-stack {
    right: 14px;
    left: 14px;
    bottom: 14px;
    width: auto;
  }
}
</style>
