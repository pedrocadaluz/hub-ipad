/**
 * Hub iPad - Ponto de entrada do frontend
 * Vanilla ES Modules, compatível com Safari 15.6 (iPadOS 15.8)
 */
import { renderCPU, renderMemory, renderNetwork, renderDiskBattery } from './components/metric-cards.js';
import { renderQuotaWidget } from './components/quota-widget.js';
import { renderFocusWidget } from './components/focus-widget.js';
import { renderServicesWidget } from './components/services-widget.js';
import { initGlance } from './components/glance.js';
import { abrirGlanceCota } from './components/glance-quota.js';
import { abrirGlanceFoco } from './components/glance-foco.js';
import { abrirGlanceGitHub } from './components/glance-github.js';
import { abrirGlanceRender } from './components/glance-render.js';
import { abrirGlanceSupabase } from './components/glance-supabase.js';
import { abrirGlanceVercel } from './components/glance-vercel.js';
import { initLayoutEditor, aplicarLayout } from './components/layout-editor.js';
import { buscarEstado, buscarLayout, salvarPrivacidade } from './api.js';

let estadoAtual = null;
let pollTimer = null;

export function abrirGlanceServico(id) {
  if (id === 'github') abrirGlanceGitHub();
  else if (id === 'render') abrirGlanceRender();
  else if (id === 'supabase') abrirGlanceSupabase();
  else if (id === 'vercel') abrirGlanceVercel();
}

// Expõe globalmente para uso direto
window.abrirGlanceCota = abrirGlanceCota;
window.abrirGlanceFoco = abrirGlanceFoco;
window.abrirGlanceServico = abrirGlanceServico;

export function mostrarSessaoExpirada(mostrar = true) {
  let overlay = document.getElementById('session-expired-overlay');
  if (mostrar) {
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'session-expired-overlay';
      overlay.className = 'session-expired-overlay';

      const card = document.createElement('div');
      card.className = 'session-expired-card';

      const iconDiv = document.createElement('div');
      iconDiv.className = 'session-expired-icon';

      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('viewBox', '0 0 24 24');
      svg.setAttribute('width', '28');
      svg.setAttribute('height', '28');
      svg.setAttribute('fill', 'none');
      svg.setAttribute('stroke', 'currentColor');
      svg.setAttribute('stroke-width', '2');
      svg.setAttribute('stroke-linecap', 'round');
      svg.setAttribute('stroke-linejoin', 'round');

      const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      rect.setAttribute('x', '3');
      rect.setAttribute('y', '11');
      rect.setAttribute('width', '18');
      rect.setAttribute('height', '11');
      rect.setAttribute('rx', '2');
      rect.setAttribute('ry', '2');

      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', 'M7 11V7a5 5 0 0 1 10 0v4');

      svg.appendChild(rect);
      svg.appendChild(path);
      iconDiv.appendChild(svg);

      const title = document.createElement('div');
      title.className = 'session-expired-title';
      title.textContent = 'Sessão expirada';

      const desc = document.createElement('div');
      desc.className = 'session-expired-desc';
      desc.textContent = 'Escaneie o QR code no PC de novo.';

      card.appendChild(iconDiv);
      card.appendChild(title);
      card.appendChild(desc);
      overlay.appendChild(card);

      const app = document.getElementById('app');
      if (app) app.appendChild(overlay);
    }
    overlay.style.display = 'flex';
  } else {
    if (overlay) overlay.style.display = 'none';
  }
}
window.mostrarSessaoExpirada = mostrarSessaoExpirada;

async function atualizarEstado() {
  const res = await buscarEstado();

  const statusDot = document.getElementById('header-status-dot');
  const statusLabel = document.getElementById('header-status-label');

  if (!res.sucesso) {
    if (res.status === 401 || res.erro === 'sessao_expirada') {
      mostrarSessaoExpirada(true);
      return;
    }
    mostrarSessaoExpirada(false);
    if (statusDot) statusDot.className = 'status-dot warn';
    if (statusLabel) statusLabel.textContent = 'RECONECTANDO';
    return;
  }

  mostrarSessaoExpirada(false);

  estadoAtual = res.dados;

  // 1. Cabeçalho
  if (estadoAtual.pc && estadoAtual.pc.estado === 'ok') {
    if (statusDot) statusDot.className = 'status-dot';
    if (statusLabel) statusLabel.textContent = 'PC LIGADO';
  } else {
    if (statusDot) statusDot.className = 'status-dot warn';
    if (statusLabel) statusLabel.textContent = 'SEM SINAL';
  }

  // 2. Faixa do Computador
  if (estadoAtual.pc && estadoAtual.pc.valor) {
    const pc = estadoAtual.pc.valor;
    renderCPU(document.getElementById('card-cpu'), pc.cpu);
    renderMemory(document.getElementById('card-memory'), pc.memoria);
    renderNetwork(document.getElementById('card-network'), pc.internet);
    renderDiskBattery(document.getElementById('card-disk-battery'), pc.disco, pc.bateria);
  }

  // 3. Faixa do Meio: Cotas e Foco
  renderQuotaWidget(document.getElementById('card-cotas'), estadoAtual.cotas, (providerId) => {
    document.querySelectorAll('.cota-row, .cota-outras').forEach(r => r.classList.remove('is-active'));
    const target = document.querySelector(`[data-id="${providerId}"]`);
    if (target) target.classList.add('is-active');
    abrirGlanceCota(providerId);
  });

  renderFocusWidget(document.getElementById('card-foco'), estadoAtual.foco, () => {
    abrirGlanceFoco(estadoAtual.foco);
  });

  // 4. Faixa de Serviços
  renderServicesWidget(document.getElementById('row-services'), estadoAtual.servicos, (serviceId) => {
    document.querySelectorAll('.service-card').forEach(c => c.classList.remove('is-active'));
    const target = document.querySelector(`[data-service="${serviceId}"]`);
    if (target) target.classList.add('is-active');
    abrirGlanceServico(serviceId);
  });
}

async function iniciarPolling() {
  if (pollTimer) clearInterval(pollTimer);
  await atualizarEstado();
  pollTimer = setInterval(atualizarEstado, 3000);
}

document.addEventListener('DOMContentLoaded', async () => {
  initGlance();

  // Inicializa layout
  const layout = await buscarLayout();
  initLayoutEditor(layout);

  // Inicia atualização contínua a cada 3s e aguarda o primeiro ciclo
  await iniciarPolling();

  // Se houver parâmetro ?glance= na URL, abre automaticamente (útil para QA e deep link)
  const params = new URLSearchParams(window.location.search);
  const glanceParam = params.get('glance');
  if (glanceParam) {
    if (glanceParam === 'foco') {
      abrirGlanceFoco(estadoAtual ? estadoAtual.foco : null);
    } else if (['claude', 'codex', 'antigravity', 'outras'].includes(glanceParam)) {
      abrirGlanceCota(glanceParam);
    } else if (['github', 'render', 'supabase', 'vercel'].includes(glanceParam)) {
      abrirGlanceServico(glanceParam);
    }
  }

  // Se houver parâmetro ?edit=1 na URL, abre modo edição
  if (params.get('edit') === '1') {
    const btnLayout = document.getElementById('btn-layout');
    if (btnLayout) btnLayout.click();
  }

  // Se houver parâmetro ?expirado=1 ou ?expired=1 na URL, exibe tela de sessão expirada para QA
  if (params.get('expirado') === '1' || params.get('expired') === '1') {
    mostrarSessaoExpirada(true);
  }
});
