import { reactive } from 'vue';

let proximoId = 1;

export const toastState = reactive({
  itens: [],
});

const timers = new Map();

export function removerToast(id) {
  const timer = timers.get(id);
  if (timer) {
    clearTimeout(timer);
    timers.delete(id);
  }
  const idx = toastState.itens.findIndex((item) => item.id === id);
  if (idx >= 0) toastState.itens.splice(idx, 1);
}

export function mostrarToast(mensagem, { tipo = 'info', titulo = '', duracao = 4500 } = {}) {
  if (!mensagem) return null;
  const id = proximoId++;
  toastState.itens.push({ id, tipo, titulo, mensagem });

  // Mantém no máximo 4 notificações empilhadas na tela
  if (toastState.itens.length > 4) {
    removerToast(toastState.itens[0].id);
  }

  if (duracao > 0) {
    timers.set(id, setTimeout(() => removerToast(id), duracao));
  }
  return id;
}

export const toast = {
  sucesso: (mensagem, opcoes = {}) => mostrarToast(mensagem, { tipo: 'ok', ...opcoes }),
  erro: (mensagem, opcoes = {}) => mostrarToast(mensagem, { tipo: 'danger', duracao: 6000, ...opcoes }),
  aviso: (mensagem, opcoes = {}) => mostrarToast(mensagem, { tipo: 'warn', duracao: 5200, ...opcoes }),
  info: (mensagem, opcoes = {}) => mostrarToast(mensagem, { tipo: 'info', ...opcoes }),
  remover: removerToast,
};
