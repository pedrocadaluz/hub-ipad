/**
 * LayoutEditor: Modo de edição de layout
 * Permite mostrar/esconder blocos, reordenar por toque/clique e restaurar padrão
 * Salva as alterações em /api/layout e no localStorage
 */
import { DEFAULT_LAYOUT, salvarLayout } from '../api.js';

let modoEdicao = false;
let layoutAtual = null;

const NOMES_BLOCOS = {
  cpu: 'CPU',
  memoria: 'MEMÓRIA',
  internet: 'INTERNET',
  disco_bateria: 'DISCO E BATERIA',
  cotas: 'COTAS DE IA',
  foco: 'FOCO DA SEMANA',
  servicos: 'SERVIÇOS'
};

const ELEMENTOS_BLOCOS = {
  cpu: 'card-cpu',
  memoria: 'card-memory',
  internet: 'card-network',
  disco_bateria: 'card-disk-battery',
  cotas: 'card-cotas',
  foco: 'card-foco',
  servicos: 'section-services'
};

export function aplicarLayout(layout) {
  if (!layout || !Array.isArray(layout.blocos)) return;
  layoutAtual = JSON.parse(JSON.stringify(layout));

  layout.blocos.forEach(b => {
    const elId = ELEMENTOS_BLOCOS[b.id];
    const el = document.getElementById(elId);
    if (!el) return;

    el.style.order = b.ordem;

    if (!modoEdicao) {
      el.style.display = b.visivel ? '' : 'none';
      el.classList.remove('is-block-hidden');
    } else {
      el.style.display = '';
      if (!b.visivel) {
        el.classList.add('is-block-hidden');
      } else {
        el.classList.remove('is-block-hidden');
      }
    }
  });
}

export function initLayoutEditor(layoutInicial, onLayoutChange) {
  layoutAtual = layoutInicial ? JSON.parse(JSON.stringify(layoutInicial)) : JSON.parse(JSON.stringify(DEFAULT_LAYOUT));
  const btnLayout = document.getElementById('btn-layout');
  const headerRight = btnLayout ? btnLayout.parentElement : null;

  if (!btnLayout || !headerRight) return;

  // Botão para restaurar padrão (aparece só no modo edição)
  const btnRestaurar = document.createElement('button');
  btnRestaurar.className = 'btn-layout btn-restaurar-layout';
  btnRestaurar.type = 'button';
  btnRestaurar.textContent = 'RESTAURAR PADRÃO';
  btnRestaurar.style.display = 'none';
  btnRestaurar.style.marginRight = '8px';
  headerRight.insertBefore(btnRestaurar, btnLayout);

  btnRestaurar.addEventListener('click', async () => {
    layoutAtual = JSON.parse(JSON.stringify(DEFAULT_LAYOUT));
    aplicarLayout(layoutAtual);
    atualizarControlesEdicao();
    await salvarLayout(layoutAtual);
    if (typeof onLayoutChange === 'function') onLayoutChange(layoutAtual);
  });

  btnLayout.addEventListener('click', async () => {
    modoEdicao = !modoEdicao;
    const dashboard = document.getElementById('dashboard-root');

    if (modoEdicao) {
      dashboard.classList.add('edit-mode-active');
      btnLayout.classList.add('is-editing');
      btnLayout.querySelector('span').textContent = 'CONCLUIR';
      btnRestaurar.style.display = 'flex';
      montarControlesEdicao();
    } else {
      dashboard.classList.remove('edit-mode-active');
      btnLayout.classList.remove('is-editing');
      btnLayout.querySelector('span').textContent = 'EDITAR LAYOUT';
      btnRestaurar.style.display = 'none';
      removerControlesEdicao();
      aplicarLayout(layoutAtual);
      await salvarLayout(layoutAtual);
      if (typeof onLayoutChange === 'function') onLayoutChange(layoutAtual);
    }
  });

  aplicarLayout(layoutAtual);
}

function montarControlesEdicao() {
  removerControlesEdicao();

  layoutAtual.blocos.forEach((b, idx) => {
    const elId = ELEMENTOS_BLOCOS[b.id];
    const el = document.getElementById(elId);
    if (!el) return;

    const overlay = document.createElement('div');
    overlay.className = 'edit-control-bar';
    overlay.dataset.blockId = b.id;

    // Título e indicador
    const label = document.createElement('span');
    label.className = 'edit-control-label';
    label.textContent = `${NOMES_BLOCOS[b.id]} · Ordem ${b.ordem}`;
    overlay.appendChild(label);

    const actions = document.createElement('div');
    actions.className = 'edit-control-actions';

    // Mover para esquerda/cima
    const btnLeft = document.createElement('button');
    btnLeft.className = 'btn-edit-action';
    btnLeft.type = 'button';
    btnLeft.innerHTML = '‹';
    btnLeft.title = 'Mover para trás';
    btnLeft.addEventListener('click', (e) => {
      e.stopPropagation();
      moverBloco(b.id, -1);
    });
    actions.appendChild(btnLeft);

    // Mover para direita/baixo
    const btnRight = document.createElement('button');
    btnRight.className = 'btn-edit-action';
    btnRight.type = 'button';
    btnRight.innerHTML = '›';
    btnRight.title = 'Mover para frente';
    btnRight.addEventListener('click', (e) => {
      e.stopPropagation();
      moverBloco(b.id, 1);
    });
    actions.appendChild(btnRight);

    // Chave liga/desliga (Visível / Oculto)
    const btnToggleVis = document.createElement('button');
    btnToggleVis.className = `btn-edit-toggle ${b.visivel ? 'is-visible' : 'is-hidden'}`;
    btnToggleVis.type = 'button';
    btnToggleVis.textContent = b.visivel ? 'VISÍVEL' : 'OCULTO';
    btnToggleVis.addEventListener('click', (e) => {
      e.stopPropagation();
      b.visivel = !b.visivel;
      btnToggleVis.className = `btn-edit-toggle ${b.visivel ? 'is-visible' : 'is-hidden'}`;
      btnToggleVis.textContent = b.visivel ? 'VISÍVEL' : 'OCULTO';
      aplicarLayout(layoutAtual);
    });
    actions.appendChild(btnToggleVis);

    overlay.appendChild(actions);
    el.appendChild(overlay);
  });
}

function removerControlesEdicao() {
  document.querySelectorAll('.edit-control-bar').forEach(el => el.remove());
}

function atualizarControlesEdicao() {
  montarControlesEdicao();
}

function moverBloco(id, direcao) {
  const index = layoutAtual.blocos.findIndex(b => b.id === id);
  if (index === -1) return;

  const novoIndex = index + direcao;
  if (novoIndex < 0 || novoIndex >= layoutAtual.blocos.length) return;

  // Troca ordem na lista
  const temp = layoutAtual.blocos[index];
  layoutAtual.blocos[index] = layoutAtual.blocos[novoIndex];
  layoutAtual.blocos[novoIndex] = temp;

  // Reatribui ordens 1..N
  layoutAtual.blocos.forEach((b, i) => {
    b.ordem = i + 1;
  });

  aplicarLayout(layoutAtual);
  montarControlesEdicao();
}
